use std::fs;
use std::path::Path;
use build_errors::generate_error_modules;

fn walk_dirs(dir: &Path) -> std::io::Result<()> {
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let path = entry.path();
        if path.is_file() {
            // 输出每个文件，让 Cargo 监视它
            println!("cargo:rerun-if-changed={}", path.display());
        } else if path.is_dir() {
            walk_dirs(&path)?; // 递归子目录
        }
    }
    Ok(())
}

fn build_error_files() {
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-changed=build_errors");
    let error_dir = Path::new("errors");
    if error_dir.exists() {
        // 递归遍历 errors/ 下所有文件
        walk_dirs(error_dir).expect("failed to walk errors directory");
    } else {
        eprintln!("Warning: errors/ directory not found");
    }

    let error_dir = Path::new("errors");
    generate_error_modules(error_dir).expect("generate error modules failed!");
}

fn main() {
    build_error_files();
    tauri_build::build()
}
