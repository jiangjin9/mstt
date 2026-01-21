use std::env;

use fsg::{fsgs_bin};

fn main() {
    // 获取当前工作目录
    let current_dir = env::current_dir().expect("Failed to get current directory");
    let filename = current_dir.join(r#"rust\fsg\tests\pbtxt\subgraph.pbtxt"#);
    let path = filename.to_str().expect("Failed to convert path to string");
    match fsgs_bin(path, 2, 2, 7, true) {
        Ok(fsgs) => {
            println!("{}", fsgs.len());
        }
        Err(err) => panic!("Error occurred while parsing ONNX model: {}", err),
    }
}
