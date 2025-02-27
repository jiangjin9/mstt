use prost_build::Config;

fn main() {
    let mut config = Config::new();
    config.type_attribute(".", "#[derive(serde::Serialize, serde::Deserialize)]");
    config
        .compile_protos(&["proto/mind_ir.proto", "proto/ge_ir.proto", "proto/ge_onnx.proto"], &[
            "proto",
        ])
        .unwrap();
} 
