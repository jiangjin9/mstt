// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.


mod onnx {
    include!("./gen.rs");
}

use anyhow::Result;
use ahash::{HashMap, HashMapExt};
use onnx::{
    AttributeProto, GraphProto, ModelProto, NodeProto, SparseTensorProto, TensorProto,
    attribute_proto::AttributeType,
    tensor_proto::{DataLocation, DataType},
};
use smartstring::alias::String;

use super::parse_pbtxt;
use crate::{AttrValue, AttrValue::{StringLike, TensorVal, TensorVals}, Model, Node, FlatModel, SmartStringExt, Subgraph, Tensor};
pub fn parse_onnx_pbtxt(path: &str) -> Result<Model> {
    parse_pbtxt::<ModelProto>(path).map(|m| m.into())
}

pub fn parse_onnx_pbtxt_flat(path: &str) -> Result<FlatModel> {
    parse_pbtxt::<ModelProto>(path).map(|m| m.into())
}

/// ## Temporary Compatibility in `From<ModelProto>` Implementation
///
/// The `Model` struct requires owning types (e.g., `String`, `Vec<u8>`) for long-term data integrity.
impl From<ModelProto> for FlatModel {
    fn from(value: ModelProto) -> Self {
        let Some(graph) = value.graph.0 else { unreachable!() };

        let mut ctx = GraphParsingContext::new();
        ctx.preprocess(&graph);
        ctx.process_io();
        ctx.process_graph(&graph);
        ctx.attach_tensor();

        return FlatModel {
            name: String::from(&graph.name),
            nodes: ctx.nodes.into_iter().map(|(k, v)| (String::from(k), v)).collect(),
            edges: ctx.edges.into_iter().map(|(s, t)| (String::from(s), String::from(t))).collect(),
            parameters: HashMap::new(),
            subgraphes: ctx
                .subgraphs
                .into_iter()
                .map(|k| (String::from(k), Subgraph { name: String::from(k) }))
                .collect(),
            nesting_map: ctx
                .nesting_map
                .into_iter()
                .map(|(c, p)| (String::from(c), String::from(p)))
                .collect(),
        };
    }
}

impl From<ModelProto> for Model {
    fn from(value: ModelProto) -> Self {
        let Some(graph) = value.graph.0 else { unreachable!() };

        let mut ctx = RecursiveGraphParsingContext::new();
        ctx.process_all(&graph);

        transform_model(ctx)
    }
}

fn transform_model(ctx: RecursiveGraphParsingContext) -> Model {
    return Model {
        name: String::from(ctx.name),
        nodes: ctx.nodes.into_iter().map(|(k, v)| (String::from(k), v)).collect(),
        edges: ctx.edges.into_iter().map(|(s, t)| (String::from(s), String::from(t))).collect(),
        parameters: HashMap::new(),
        subgraphes: ctx
            .subgraphes
            .into_iter()
            .map(|k| (String::from(k.name), transform_model(*k)))
            .collect(),
    };
}

/// # Design Rationale: GraphParsingContext and Memory Management
///
/// The `GraphParsingContext` struct uses references (`&'a T`) for all its
/// fields to optimize memory efficiency and performance during parsing:
///
/// - **Zero-Copy Parsing**:
///   By borrowing data from the original ONNX protobuf structures (`NodeProto`, `GraphProto`, etc.),
///   we avoid unnecessary heap allocations and deep copies.
///   This is critical when dealing with large models where memory usage must be minimized.
///
/// - **Temporal Validity**:
///   The context only needs to hold valid references during the parsing phase.
///   Once parsing completes, ownership of the final structured data (`Model`) is transferred elsewhere.
///
/// - **Lifetime Alignment**:
///   All parsed elements share the same lifetime (`'a`) tied to the input `GraphProto`,
///   ensuring safe access without runtime overhead.
struct GraphParsingContext<'a> {
    raw_nodes: Vec<&'a NodeProto>,
    nodes: HashMap<&'a str, Node>,
    edges: Vec<(&'a str, &'a str)>,
    tensors: HashMap<&'a str, Tensor>,
    subgraphs: Vec<&'a str>,
    input_count_map: HashMap<&'a str, i32>,
    output_count_map: HashMap<&'a str, i32>,
    nesting_map: HashMap<&'a str, &'a str>,
}

impl<'a> GraphParsingContext<'a> {
    fn new() -> Self {
        Self {
            raw_nodes: vec![],
            nodes: HashMap::new(),
            edges: Vec::new(),
            tensors: HashMap::new(),
            subgraphs: vec![],
            input_count_map: HashMap::new(),
            output_count_map: HashMap::new(),
            nesting_map: HashMap::new(),
        }
    }

    fn preprocess(&mut self, g: &'a GraphProto) {
        use AttributeType::*;

        for node in &g.node {
            self.raw_nodes.push(node);

            for attr in &node.attribute {
                match attr.type_.enum_value_or_default() {
                    GRAPH =>
                        if let Some(graph) = attr.g.as_ref() {
                            self.subgraphs.push(&node.name);
                            self.preprocess(graph)
                        },
                    GRAPHS => attr.graphs.iter().for_each(|g| self.preprocess(g)),
                    _ => {}
                }
            }
        }
    }

    fn process_io(&mut self) {
        for raw_node in &self.raw_nodes {
            for i in &raw_node.input {
                self.input_count_map.entry(i).and_modify(|x| *x += 1).or_insert(1);
            }

            for o in &raw_node.output {
                self.output_count_map.entry(o).and_modify(|x| *x += 1).or_insert(1);
            }
        }
    }

    fn process_graph(&mut self, graph: &'a GraphProto) {
        for node in &graph.node {
            self.process_node(node)
        }
    }

    fn process_node(&mut self, node: &'a NodeProto) {
        if self.handle_constant(node) {
            return;
        }

        let mut dynamic = false;
        let mut is_subgraph = false;
        let mut attributes = HashMap::new();
        for attr in &node.attribute {
            if let Some(value) = self.process_attr(attr, &node.name) {
                attributes.insert(String::from(&attr.name), value);
            } else {
                is_subgraph = true
            }

            if attr.is_dyn_shape() {
                dynamic = true
            }
        }

        if !is_subgraph {
            let name: &'a str = &node.name;
            #[allow(non_snake_case)]
            let opType = String::from(&node.op_type);
            let input = String::from_slice(&node.input);
            let output = String::from_slice(&node.output);

            self.nodes.insert(
                name,
                Node {
                    name: String::from(name),
                    opType,
                    input,
                    output,
                    attributes,
                    dynamic,
                    tensors: vec![],
                },
            );

            self.collect_edges(node);
        }
    }

    fn collect_edges(&mut self, node: &'a NodeProto) {
        let name = &node.name;
        for output in &node.output {
            for rn in &self.raw_nodes {
                if rn.input.contains(&output) && name != &rn.name {
                    self.edges.push((name, &rn.name));
                }
            }
        }
    }

    fn process_attr(&mut self, attr: &'a AttributeProto, name: &'a str) -> Option<AttrValue> {
        use AttributeType::*;

        let discriminator: AttributeType = attr.type_.enum_value().unwrap_or_default();

        let value: AttrValue;
        match discriminator {
            UNDEFINED => value = StringLike(String::from("")),
            FLOAT => value = StringLike(String::from_f32(attr.f)),
            INT => value = StringLike(String::from_i64(attr.i)),
            STRING => value = StringLike(String::from_vecu8(&attr.s)),
            TENSOR => value = TensorVal(TensorFormatter::fmt(attr.t.as_ref()?)),
            GRAPH => {
                let graph = attr.g.as_ref()?;
                for subnode in &graph.node {
                    self.nesting_map.insert(&subnode.name, name);
                    self.process_node(subnode);
                }
                return None;
            }
            SPARSE_TENSOR =>
                value = StringLike(String::from_i64s(&attr.sparse_tensor.as_ref()?.dims)),
            FLOATS => value = StringLike(String::from_f32s(&attr.floats)),
            INTS => value = StringLike(String::from_i64s(&attr.ints)),
            STRINGS => value = StringLike(String::from_2dvecu8(&attr.strings)),
            TENSORS => value = format_tensors(&attr.tensors),
            GRAPHS => unimplemented!(),
            SPARSE_TENSORS => value = format_tensors(&attr.sparse_tensors),
        };

        Some(value)
    }

    fn handle_constant(&mut self, node: &'a NodeProto) -> bool {
        let constant = self.is_constant_node(node);

        let attribute = if constant { node.attribute.first() } else { None };

        if let Some(attribute) = attribute {
            if attribute.is_tensor() {
                let tensor = Tensor::of(RawTensor::T(&*attribute.t));
                let tgt = &node.output[0];

                for raw_node in &self.raw_nodes {
                    if raw_node.input.contains(tgt) {
                        self.tensors.insert(&raw_node.name, tensor);
                        break;
                    }
                }

                return true;
            }

            if attribute.is_sparse_tensor() {
                let tensor = Tensor::of(RawTensor::ST(&*attribute.sparse_tensor));
                let tgt = &node.output[0];

                for raw_node in &self.raw_nodes {
                    if raw_node.input.contains(tgt) {
                        self.tensors.insert(&raw_node.name, tensor);
                        break;
                    }
                }

                return true;
            }
        }

        false
    }

    fn is_constant_node(&self, node: &NodeProto) -> bool {
        node.op_type == "Constant"
            && node.attribute.len() == 1
            && node.input.len() == 0
            && node.output.len() == 1
            && self.input_count_map.get(node.output[0].as_str()) == Some(&1)
            && self.output_count_map.get(node.output[0].as_str()) == Some(&1)
    }

    fn attach_tensor(&mut self) {
        for (id, tensor) in &self.tensors {
            if let Some(node) = self.nodes.get_mut(id) {
                node.tensors.push(tensor.clone())
            }
        }
    }
}

struct RecursiveGraphParsingContext<'a> {
    name: &'a str,
    raw_nodes: Vec<&'a NodeProto>,
    nodes: HashMap<&'a str, Node>,
    edges: Vec<(&'a str, &'a str)>,
    tensors: HashMap<&'a str, Tensor>,
    subgraphes: Vec<Box<RecursiveGraphParsingContext<'a>>>,
    input_count_map: HashMap<&'a str, i32>,
    output_count_map: HashMap<&'a str, i32>,
}

impl<'a> RecursiveGraphParsingContext<'a> {
    fn new() -> Self {
        Self {
            name: "",
            raw_nodes: vec![],
            nodes: HashMap::new(),
            edges: Vec::new(),
            tensors: HashMap::new(),
            subgraphes: vec![],
            input_count_map: HashMap::new(),
            output_count_map: HashMap::new(),
        }
    }

    pub fn process_all(&mut self, graph: &'a GraphProto) {
        self.name = &graph.name;
        self.preprocess(&graph);
        self.process_io();
        self.process_graph(&graph);
        self.attach_tensor();
    }

    /// 平铺所有非子图节点到 raw_nodes
    fn preprocess(&mut self, g: &'a GraphProto) {
        use AttributeType::*;

        for node in &g.node {
            self.raw_nodes.push(node);
        }
    }

    fn process_io(&mut self) {
        for raw_node in &self.raw_nodes {
            for i in &raw_node.input {
                self.input_count_map.entry(i).and_modify(|x| *x += 1).or_insert(1);
            }

            for o in &raw_node.output {
                self.output_count_map.entry(o).and_modify(|x| *x += 1).or_insert(1);
            }
        }
    }

    fn process_graph(&mut self, graph: &'a GraphProto) {
        for node in &graph.node {
            self.process_node(node)
        }
    }

    fn process_node(&mut self, node: &'a NodeProto) {
        if self.handle_constant(node) {
            return;
        }

        let mut dynamic = false;
        let mut is_subgraph = false;
        let mut attributes = HashMap::new();
        for attr in &node.attribute {
            if let Some(value) = self.process_attr(attr) {
                attributes.insert(String::from(&attr.name), value);
            } else {
                is_subgraph = true
            }

            if attr.is_dyn_shape() {
                dynamic = true
            }
        }

        if !is_subgraph {
            let name: &'a str = &node.name;
            #[allow(non_snake_case)]
            let opType = String::from(&node.op_type);
            let input = String::from_slice(&node.input);
            let output = String::from_slice(&node.output);

            self.nodes.insert(
                name,
                Node {
                    name: String::from(name),
                    opType,
                    input,
                    output,
                    attributes,
                    dynamic,
                    tensors: vec![],
                },
            );

            self.collect_edges(node);
        }
    }

    fn collect_edges(&mut self, node: &'a NodeProto) {
        let name = &node.name;
        for output in &node.output {
            for rn in &self.raw_nodes {
                if rn.input.contains(&output) && name != &rn.name {
                    self.edges.push((name, &rn.name));
                }
            }
        }
    }

    fn process_attr(&mut self, attr: &'a AttributeProto) -> Option<AttrValue> {
        use AttributeType::*;

        let discriminator: AttributeType = attr.type_.enum_value().unwrap_or_default();

        let value: AttrValue;
        match discriminator {
            UNDEFINED => value = StringLike(String::from("")),
            FLOAT => value = StringLike(String::from_f32(attr.f)),
            INT => value = StringLike(String::from_i64(attr.i)),
            STRING => value = StringLike(String::from_vecu8(&attr.s)),
            TENSOR => value = TensorVal(TensorFormatter::fmt(attr.t.as_ref()?)),
            GRAPH => {
                let graph = attr.g.as_ref()?;
                let mut ctx = RecursiveGraphParsingContext::new();
                ctx.process_all(graph);
                self.subgraphes.push(Box::from(ctx));
                return None;
            }
            SPARSE_TENSOR =>
                value = StringLike(String::from_i64s(&attr.sparse_tensor.as_ref()?.dims)),
            FLOATS => value = StringLike(String::from_f32s(&attr.floats)),
            INTS => value = StringLike(String::from_i64s(&attr.ints)),
            STRINGS => value = StringLike(String::from_2dvecu8(&attr.strings)),
            TENSORS => value = format_tensors(&attr.tensors),
            GRAPHS => unimplemented!(),
            SPARSE_TENSORS => value = format_tensors(&attr.sparse_tensors),
        };

        Some(value)
    }

    fn handle_constant(&mut self, node: &'a NodeProto) -> bool {
        let constant = self.is_constant_node(node);

        let attribute = if constant { node.attribute.first() } else { None };

        if let Some(attribute) = attribute {
            if attribute.is_tensor() {
                let tensor = Tensor::of(RawTensor::T(&*attribute.t));
                let tgt = &node.output[0];

                for raw_node in &self.raw_nodes {
                    if raw_node.input.contains(tgt) {
                        self.tensors.insert(&raw_node.name, tensor);
                        break;
                    }
                }

                return true;
            }

            if attribute.is_sparse_tensor() {
                let tensor = Tensor::of(RawTensor::ST(&*attribute.sparse_tensor));
                let tgt = &node.output[0];

                for raw_node in &self.raw_nodes {
                    if raw_node.input.contains(tgt) {
                        self.tensors.insert(&raw_node.name, tensor);
                        break;
                    }
                }

                return true;
            }
        }

        false
    }

    fn is_constant_node(&self, node: &NodeProto) -> bool {
        node.op_type == "Constant"
            && node.attribute.len() == 1
            && node.input.len() == 0
            && node.output.len() == 1
            && self.input_count_map.get(node.output[0].as_str()) == Some(&1)
            && self.output_count_map.get(node.output[0].as_str()) == Some(&1)
    }

    fn attach_tensor(&mut self) {
        for (id, tensor) in &self.tensors {
            if let Some(node) = self.nodes.get_mut(id) {
                node.tensors.push(tensor.clone())
            }
        }
    }
}

impl AttributeProto {
    fn is_tensor(&self) -> bool {
        self.name == "value"
            && self.type_.enum_value() == Ok(AttributeType::TENSOR)
            && self.t.is_some()
    }

    fn is_sparse_tensor(&self) -> bool {
        self.name == "sparse_value"
            && self.type_.enum_value() == Ok(AttributeType::SPARSE_TENSOR)
            && self.sparse_tensor.is_some()
    }

    fn is_dyn_shape(&self) -> bool {
        self.i == 1 && (self.name == "_is_unknown_shape" || self.name == "_force_unknown_shape")
    }
}

impl DataType {
    fn as_str(&self) -> &str {
        use DataType::*;

        match self {
            FLOAT => "FLOAT",
            UINT8 => "UINT8",
            INT8 => "INT8",
            UINT16 => "UINT16",
            INT16 => "INT16",
            INT32 => "INT32",
            INT64 => "INT64",
            STRING => "STRING",
            BOOL => "BOOL",
            FLOAT16 => "FLOAT16",
            DOUBLE => "DOUBLE",
            UINT32 => "UINT32",
            UINT64 => "UINT64",
            COMPLEX64 => "COMPLEX64",
            COMPLEX128 => "COMPLEX128",
            BFLOAT16 => "BFLOAT16",
            FLOAT8E4M3FN => "FLOAT8E4M3FN",
            FLOAT8E5M2 => "FLOAT8E5M2",
            UNDEFINED => "UNDEFINED",
        }
    }
}

struct TensorType<'a> {
    dtype: DataType,
    shape: &'a [i64],
    layout: &'static str,
}

impl<'a> TensorType<'a> {
    fn new(dtype: DataType, shape: &'a [i64], layout: &'static str) -> Self {
        Self { dtype, shape, layout }
    }
}

fn fmt_tensor(dtype: DataType, shape: &[i64], layout: &str) -> String {
    String::from(format!("{}[{}] {}", dtype.as_str(), String::from_i64s(shape), layout))
}

enum RawTensor<'a> {
    T(&'a TensorProto),
    ST(&'a SparseTensorProto),
}

impl<'a> RawTensor<'a> {
    fn name(&self) -> &'a str {
        match self {
            RawTensor::T(t) => &t.name,
            RawTensor::ST(st) => &st.values.name,
        }
    }

    fn location(&self) -> &'a str {
        let loc = match self {
            RawTensor::T(t) => t.data_location.enum_value(),
            RawTensor::ST(st) => st.values.data_location.enum_value(),
        };

        match loc {
            Ok(l) => match l {
                DataLocation::DEFAULT => "",
                DataLocation::EXTERNAL => "external",
            },
            _ => "undefined",
        }
    }
}

impl Tensor {
    fn of(t: RawTensor) -> Tensor {
        let name = String::from(t.name());
        let category = "Constant";
        let location = String::from(t.location());
        let repr: String;

        match t {
            RawTensor::T(t) => repr = fmt_tensor(t.dtype.enum_value_or_default(), &t.dims, ""),
            RawTensor::ST(st) => {
                repr =
                    fmt_tensor(st.values.dtype.enum_value_or_default(), &st.values.dims, "sparse");
            }
        }

        Self { name, category, repr, location }
    }
}

impl TensorFormatter for TensorProto {
    fn fmt(&self) -> String {
        let dims = String::from_i64s(&self.dims);

        format!("{:?}({})", self.dtype.enum_value().unwrap(), dims).into()
    }
}

impl TensorFormatter for SparseTensorProto {
    fn fmt(&self) -> String {
        String::from_i64s(&self.dims)
    }
}

trait TensorFormatter {
    fn fmt(&self) -> String;
}

#[inline]
fn format_tensors<T>(tensors: &[T]) -> AttrValue
where
    T: TensorFormatter,
{
    if tensors.len() < 2 {
        return StringLike(tensors[0].fmt());
    }
    TensorVals(tensors.iter().map(|t| t.fmt()).collect())
}
