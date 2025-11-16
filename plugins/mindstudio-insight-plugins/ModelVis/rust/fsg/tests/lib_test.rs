/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::env;

use fsg::{fsgs_bin};

#[test]
fn test_parse_then_get_fsg_onnx() {
    // 获取当前工作目录
    let current_dir = env::current_dir().expect("Failed to get current directory");
    let filename = current_dir.join(r#"tests\onnx\light_bvlc_alexnet.onnx"#);
    let path = filename.to_str().expect("Failed to convert path to string");
    match fsgs_bin(path, 2, 2, 10) {
        Ok(fsgs) => {
            assert_eq!(24, fsgs.len());
        },
        Err(err) => panic!("Error occurred while parsing ONNX model: {}", err),
    }
}

#[test]
fn test_parse_then_get_fsg_pbtxt() {
    // 获取当前工作目录
    let current_dir = env::current_dir().expect("Failed to get current directory");
    let filename = current_dir.join(r#"tests\pbtxt\subgraph.pbtxt"#);
    let path = filename.to_str().expect("Failed to convert path to string");
    match fsgs_bin(path, 4, 2, 8) {
        Ok(fsgs) => {
            assert_eq!(26, fsgs.len());
        },
        Err(err) => panic!("Error occurred while parsing PBTXT model: {}", err),
    }
}
