use std::{
    borrow::Cow,
    fs::File,
    io::{BufReader, Read},
};
use std::collections::HashMap;
use ahash::{HashMap, HashMapExt, HashSet, HashSetExt};
use quick_protobuf::{BytesReader, MessageRead};
use serde::{Deserialize, Serialize};

use crate::{
    proto::mind_ir::{
        AttributeProto, ModelProto, NodeProto, TensorProto, mod_AttributeProto::AttributeType,
        mod_TensorProto::TensorDataType,
    }
};

#[derive(Debug, Serialize, Deserialize)]
struct Tensor {
    pub dtype: TensorDataType,
    pub dims: Vec<i64>,
}

#[allow(non_snake_case)]
#[derive(Debug, Serialize, Deserialize)]
struct Node<'a> {
    pub name: Cow<'a, str>,
    pub opType: Cow<'a, str>,
    pub input: Vec<Cow<'a, str>>,
    pub output: Vec<Cow<'a, str>>,
    shapes: Cow<'a, str>,
}

#[derive(Debug, Serialize, Deserialize)]
struct Edge<'a> {
    pub source: Cow<'a, str>,
    pub target: Cow<'a, str>,
}

impl<'a> Edge<'a> {
    pub fn new(s: Cow<'a, str>, t: Cow<'a, str>) -> Self {
        Self { source: s, target: t }
    }
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Model<'a> {
    pub name: Cow<'a, str>,
    pub nodes: HashMap<Cow<'a, str>, Node<'a>>,
    // pub edges: Vec<Edge>,
    parameters: HashMap<Cow<'a, str>, Cow<'a, str>>,
}

#[inline]
fn extract_op(raw: String) -> String {
    let m = HashMap::new();
    m.insert(1,1);
    if raw.starts_with("REF::") {
        raw.try_strip_prefix("REF::").split_once(":").unwrap().0.into()
    } else {
        raw
    }
}

pub fn quick_parse_model<'a>(path: &str) -> Option<Model> {
    let file = File::open(path).unwrap();
    let mut buf_reader = BufReader::new(file);
    let mut buffer = vec![];
    buf_reader.read_to_end(&mut buffer).unwrap();
    let mut reader = BytesReader::from_bytes(&buffer);
    let model_proto = ModelProto::from_reader(&mut reader, &buffer).expect("Cannot read FooBar");

    if let Some(graph) = model_proto.graph {
        let mut op_types: HashMap<Cow<'a, str>, Cow<'a, str>> = HashMap::new();
        let mut node_names: HashSet<Cow<'a, str>> = HashSet::new();
        let mut node_name_map: HashMap<Cow<'a, str>, Cow<'a, str>> = HashMap::new();

        let name = graph.name.unwrap_or(Cow::from(""));
        let size = graph.node.len();

        let prefix = "";

        let mut nodes: HashMap<Cow<'a, str>, Node> = HashMap::with_capacity(size);
        // let mut edges = vec![];
        let mut parameters = HashMap::new();

        for primitive in &model_proto.primitives {
            if !primitive.attribute.is_empty() {
                op_types.insert(
                    format!("REF::{}", primitive.name).into(),
                    primitive.op_type.clone().into(),
                );
            }
        }

        for parameter in graph.parameter {
            let ps = parameter.name.try_strip_prefix(prefix);
            parameters.insert(Cow::from(ps), format_tensor(&parameter));
            node_names.insert(Cow::from(ps));
        }

        for input in graph.input {
            node_names.insert(input.name.try_strip_prefix(prefix).into());
        }

        for output in graph.output {
            node_names.insert(output.name.try_strip_prefix(prefix).into());
        }

        for node_proto in graph.node {
            let name = node_proto.name.try_strip_prefix(prefix);
            let op_type: String = node_proto.op_type.clone().into();

            if !op_types.contains_key(&node_proto.op_type) {
                for i in &node_proto.input {
                    if node_names.contains(i) {
                        node_name_map.insert(Cow::from(name), i.clone());
                    }
                }
                continue;
            }

            generate_node(
                &node_proto,
                prefix,
                &mut nodes,
                &mut node_names,
                &mut op_types,
                &mut node_name_map,
            );
        }

        let model = Model { name: name.to_string().into(), nodes, parameters };

        let mut p = name.to_string();
        p.push(':');

        let s = serde_json::to_string(&model).unwrap().replace(p.as_str(), "");
        let pm: Model = serde_json::from_str(s.as_str()).unwrap();

        return Some(pm);
    }

    None
}

fn generate_node<'a>(
    node: &'a NodeProto,
    prefix: &str,
    nodes: &mut HashMap<Cow<'a, str>, Node<'a>>,
    node_names: &'a mut HashSet<Cow<'a, str>>,
    op_types: &mut HashMap<Cow<'a, str>, Cow<'a, str>>,
    node_name_map: &'a mut HashMap<Cow<'a, str>, Cow<'a, str>>,
) {
    let node_name = node.name.try_strip_prefix(prefix);

    let op_type: String = node.op_type.clone().into();
    if !op_types.contains_key(&node.op_type) {
        for input in &node.input {
            let si: String = input.clone().into();
            if node_names.contains(input) {
                node_name_map.insert(Cow::from(node_name), input.to_owned());
            }
        }

        return;
    }

    let real_op = extract_op(op_type);

    let raw_attrs = &node.attribute;

    let mut input = vec![];
    let mut output = vec![];

    let mut shapes = Cow::from("");
    for attr in raw_attrs {
        if attr.name == "shape" {
            shapes = match attr.type_pb {
                AttributeType::TENSORS => format_tensors(&attr.tensors),
                AttributeType::TUPLE => format_tuple(&attr.values),
                _ => Cow::from(""),
            }
        }
    }

    node_names.insert(Cow::from(node_name));

    for source in &node.input {
        let mut ps = source.try_strip_prefix(prefix);
        if !node_names.contains(&Cow::from(ps)) {
            ps = node_name_map.get(ps).unwrap_or(&"".into());
        }
        if !ps.is_empty() {
            input.push(Cow::from(ps))
        }
    }

    for sink in &node.output {
        let ps = sink.try_strip_prefix(prefix);
        output.push(Cow::from(ps))
    }

    nodes.insert(Cow::from(node_name), Node {
        name: Cow::from(node_name),
        opType: Cow::from(real_op),
        input,
        output,
        shapes,
    });
}

#[inline]
fn format_tensor<'a>(tensor: &TensorProto) -> Cow<'a, str> {
    let dims = tensor.dims.iter().map(|i| i.to_string().into()).collect::<Vec<String>>().join(", ");

    format!("{:?}({})", tensor.dtype, dims).into()
}

#[inline]
fn format_tensors<'a>(tensors: &Vec<TensorProto>) -> Cow<'a, str> {
    let mut s = String::new();

    for tensor in tensors {
        s.push_str(&*format_tensor(tensor))
    }

    s.into()
}

#[inline]
fn format_tuple<'a>(values: &Vec<AttributeProto>) -> Cow<'a, str> {
    format_tensors(&values[0].tensors)
}
