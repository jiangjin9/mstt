/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::env;

use subgraph::subgraphs_onnx;

#[test]
fn test_parse_then_get_subgraph() {
    // 获取当前工作目录
    let current_dir = env::current_dir().expect("Failed to get current directory");
    let filename = current_dir.join(r#"tests\onnx\light_bvlc_alexnet.onnx"#);
    let path = filename.to_str().expect("Failed to convert path to string");
    match subgraphs_onnx(path, 2, 10) {
        Some(subgraphs) => assert_eq!(14, subgraphs.len()),
        None => println!("Error"),
    }
}