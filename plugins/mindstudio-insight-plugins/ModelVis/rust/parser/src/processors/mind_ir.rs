use std::{
    fs::File,
    io::{BufReader, Read, Result},
};

use ahash::{HashMap, HashMapExt, HashSet, HashSetExt};
use crate::mind_ir::{
    AttributeProto, ModelProto, NodeProto, PrimitiveProto, TensorProto,
    attribute_proto::AttributeType,
};
use prost::Message;
use smartstring::alias::String;

use crate::{
    model::{Model, Node},
    str_ext::StrExt,
};

/// TODO: Use `binary` translation to skip unnecessary buffer areas
pub fn parse_pb(path: &str) -> Result<ModelProto> {
    let file = File::open(path)?;
    let mut reader = BufReader::new(file);
    let mut buffer = vec![];
    reader.read_to_end(&mut buffer)?;

    let model: ModelProto = Message::decode(&*buffer)?;

    Ok(model)
}

#[allow(dead_code)]
fn extract_non_ops(primitives: Vec<PrimitiveProto>) -> HashSet<String> {
    let mut res = HashSet::new();

    for primitive in &primitives {
        if primitive.attribute.is_empty() {
            res.insert(primitive.op_type.clone().into());
        }
    }

    res
}

#[inline]
fn extract_op(raw: String) -> String {
    if raw.starts_with("REF::") {
        raw.try_strip_prefix("REF::").split_once(":").unwrap().0.into()
    } else {
        raw
    }
}

/// TODO: `Extract functions` and optimize the logic  
pub fn parse_mindir_model(path: &str) -> Option<Model> {
    match parse_pb(path) {
        Ok(model_proto) => {
            if let Some(graph) = model_proto.graph {
                let mut op_types: HashMap<String, String> = HashMap::new();
                let mut node_names: HashSet<String> = HashSet::new();
                let mut node_name_map: HashMap<String, String> = HashMap::new();

                let name = graph.name();
                let size = graph.node.len();

                let prefix = "";

                let mut nodes: HashMap<String, Node> = HashMap::with_capacity(size);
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

                for parameter in &graph.parameter {
                    let ps: String = parameter.name.try_strip_prefix(prefix).into();
                    parameters.insert(ps.clone(), format_tensor(parameter));
                    node_names.insert(ps);
                }

                for input in &graph.input {
                    node_names.insert(input.name.try_strip_prefix(prefix).into());
                }

                for output in &graph.output {
                    node_names.insert(output.name.try_strip_prefix(prefix).into());
                }

                for node_proto in &graph.node {
                    let name: String = node_proto.name.try_strip_prefix(prefix).into();
                    let op_type: String = node_proto.op_type.clone().into();

                    if !op_types.contains_key(&op_type) {
                        for i in &node_proto.input {
                            let is: String = i.clone().into();
                            if node_names.contains(&is) {
                                node_name_map.insert(name.clone(), is);
                            }
                        }
                        continue;
                    }

                    generate_node(
                        node_proto,
                        prefix,
                        &mut nodes,
                        &mut node_names,
                        &mut op_types,
                        &mut node_name_map,
                    );
                }

                let model = Model { name: name.into(), nodes, parameters };

                let mut p = name.to_string();
                p.push(':');

                let s = serde_json::to_string(&model).unwrap().replace(p.as_str(), "");
                let pm: Model = serde_json::from_str(s.as_str()).unwrap();

                return Some(pm);
            }
            None
        }
        _ => None,
    }
}

fn generate_node(
    node: &NodeProto,
    prefix: &str,
    nodes: &mut HashMap<String, Node>,
    node_names: &mut HashSet<String>,
    op_types: &mut HashMap<String, String>,
    node_name_map: &mut HashMap<String, String>,
) {
    let node_name: String = node.name.clone().into();
    let node_name = node_name.try_strip_prefix(prefix);
    let node_name_string: String = node_name.into();
    let op_type: String = node.op_type.clone().into();
    if !op_types.contains_key(&op_type) {
        for input in &node.input {
            let si: String = input.clone().into();
            if node_names.contains(&si) {
                node_name_map.insert(node_name_string.clone(), si);
            }
        }

        return;
    }

    let real_op = extract_op(op_type);

    let raw_attrs = &node.attribute;

    let mut input = vec![];
    let mut output = vec![];

    let mut shapes = String::new();
    for attr in raw_attrs {
        if attr.name == "shape" {
            shapes = match attr.r#type() {
                AttributeType::Tensors => format_tensors(&attr.tensors),
                AttributeType::Tuple => format_tuple(&attr.values),
                _ => String::new(),
            }
        }
    }

    node_names.insert(node_name_string.clone());

    for source in &node.input {
        let mut ps: String = source.try_strip_prefix(prefix).into();
        if !node_names.contains(&ps) {
            ps = node_name_map.get(&ps).unwrap_or(&"".into()).clone().into();
        }
        if !ps.is_empty() {
            input.push(ps)
        }
    }

    for sink in &node.output {
        let ps: String = sink.try_strip_prefix(prefix).into();
        output.push(ps)
    }

    nodes.insert(node_name_string.clone(), Node {
        name: node_name_string,
        opType: real_op,
        input,
        output,
        shapes,
    });
}

#[inline]
fn format_tensor(tensor: &TensorProto) -> String {
    let dims = tensor.dims.iter().map(|i| i.to_string().into()).collect::<Vec<String>>().join(", ");

    format!("{:?}({})", tensor.dtype(), dims).into()
}

#[inline]
fn format_tensors(tensors: &Vec<TensorProto>) -> String {
    let mut s = String::new();

    for tensor in tensors {
        s.push_str(format_tensor(tensor).as_str())
    }

    s
}

#[inline]
fn format_tuple(values: &Vec<AttributeProto>) -> String {
    format_tensors(&values[0].tensors)
}
