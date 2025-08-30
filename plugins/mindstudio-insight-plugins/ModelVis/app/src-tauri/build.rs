use std::path::Path;
use build_errors::generate_error_modules;

fn build_error_files() {
    println!("cargo:rerun-if-changed=errors/");
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-changed=build_errors");

    let error_dir = Path::new("errors");
    generate_error_modules(error_dir).expect("generate error modules failed!");
}

fn main() {
    build_error_files();
    tauri_build::build()
}
