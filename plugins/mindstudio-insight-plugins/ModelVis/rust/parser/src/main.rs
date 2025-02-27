use std::{
    fs::File,
    io::{BufReader, Read},
    path::Path,
    time::Instant,
};

mod proto;
mod quick;

use prost::Message;
use quick_protobuf::{BytesReader, MessageRead};
use parser::parse_mindir_model;
use crate::quick::quick_parse_model;

fn extract_file_name(file_path: &str) -> String {
    Path::new(file_path)
        .file_name()
        .and_then(|name| name.to_str())
        .map(|name| name.to_string())
        .unwrap_or_else(|| String::from(""))
}

fn prost_simplex(path: &str) {
    use parser::mind_ir::ModelProto;

    let start = Instant::now();

    let file = File::open(path).unwrap();
    let mut reader = BufReader::new(file);
    let mut buffer = vec![];
    reader.read_to_end(&mut buffer).unwrap();

    let _: ModelProto = Message::decode(&*buffer).unwrap();

    let cost = start.elapsed();

    println!("prost simplex {} 【{cost:?}】", extract_file_name(path))
}

fn quick_simplex(path: &str) {
    use proto::mind_ir::ModelProto;

    let start = Instant::now();

    let file = File::open(path).unwrap();
    let mut buf_reader = BufReader::new(file);
    let mut buffer = vec![];
    buf_reader.read_to_end(&mut buffer).unwrap();
    let mut reader = BytesReader::from_bytes(&buffer);
    let _ = ModelProto::from_reader(&mut reader, &buffer).expect("Cannot read FooBar");
    let cost = start.elapsed();

    println!("quick simplex {} 【{cost:?}】", extract_file_name(path))
}

fn quick_complex(path: &str) {
    use proto::raw::ModelProto;

    let start = Instant::now();

    let file = File::open(path).unwrap();
    let mut buf_reader = BufReader::new(file);
    let mut buffer = vec![];
    buf_reader.read_to_end(&mut buffer).unwrap();
    let mut reader = BytesReader::from_bytes(&buffer);
    let _ = ModelProto::from_reader(&mut reader, &buffer).expect("Cannot read FooBar");
    let cost = start.elapsed();

    println!("quick complex {} 【{cost:?}】", extract_file_name(path))
}

const PATH1: &str = r#"E:\pycharm\visual\multi-transformer.mindir"#;
const PATH2: &str = r#"E:\pycharm\visual\multi-transformer64.mindir"#;
const PATH3: &str = r#"E:\pycharm\visual\lenet.mindir"#;
const PATH4: &str = r#"E:\pycharm\visual\alex-net.mindir"#;
const PATH5: &str = r#"E:\pycharm\visual\resnet50_224.mindir"#;

fn bench(path: &str) {
    let s1 = Instant::now();
    quick_parse_model(path);
    let cost1 = s1.elapsed();
    let s2 = Instant::now();
    parse_mindir_model(path);
    let cost2 = s2.elapsed();

    println!("quick cost: {cost1:?}, prost cost: {cost2:?}")
}

fn main() {
    prost_simplex(PATH1);
    quick_simplex(PATH1);
    quick_complex(PATH1);

    prost_simplex(PATH2);
    quick_simplex(PATH2);
    quick_complex(PATH2);

    prost_simplex(PATH3);
    quick_simplex(PATH3);
    quick_complex(PATH3);

    prost_simplex(PATH4);
    quick_simplex(PATH4);
    quick_complex(PATH4);

    prost_simplex(PATH5);
    quick_simplex(PATH5);
    quick_complex(PATH5);

    bench(PATH1);
    bench(PATH2);
    bench(PATH3);
    bench(PATH4);
    bench(PATH5);
}
