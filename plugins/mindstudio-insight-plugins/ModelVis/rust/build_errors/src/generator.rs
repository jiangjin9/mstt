/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::{env, fs};
use std::path::Path;
use super::{ModuleMap, ERROR_FILE};

pub fn generate(modules: &ModuleMap) -> Result<(), std::io::Error> {
    let prefix = env::var("OUT_DIR").unwrap();
    let file_name = &format!("{}/{}", &prefix, ERROR_FILE);
    let out_dir = Path::new(file_name);
    fs::create_dir_all(out_dir)?;

    let mut mod_lines = vec![];

    for (module_name, module) in modules {
        let file_path = out_dir.join(format!("{}.rs", module_name));
        let mut content = String::new();

        content.push_str("// === AUTO-GENERATED ===\n");
        content.push_str(&format!("// Source: errors/{}.yaml\n", module_name));
        content.push_str("// Tool: build.rs\n");
        content.push_str("// DO NOT EDIT MANUALLY\n");
        content.push_str("// To update: modify errors/*.yaml and run `cargo build`\n//\n");
        content.push_str("// @generated\n");

        content.push_str("use crate::errors::app_error::AppError;\n");

        // 生成 enum
        content.push_str("#[derive(Debug)]\n");
        content.push_str(&format!("pub enum {} {{\n", module.meta.source_enum));
        for (name, item) in &module.errors {
            if item.fields.is_empty() {
                content.push_str(&format!("    {},\n", name));
            } else {
                let fields = item.fields.iter().map(|_| "String".to_string()).collect::<Vec<_>>().join(", ");
                content.push_str(&format!("    {}({}),\n", name, fields));
            }
        }
        content.push_str("}\n\n");

        // 生成 From<T> for AppError
        content.push_str(&format!("impl From<{}> for AppError {{\n", module.meta.source_enum));
        content.push_str(&format!("    fn from(kind: {}) -> Self {{\n", module.meta.source_enum));
        content.push_str("        match kind {\n");
        for (name, item) in &module.errors {
            let fields: Vec<&str> = item.fields.iter().map(|s| s.as_str()).collect();
            let fields_str = fields.join(", ");
            content.push_str(&format!("            {}::{}", module.meta.source_enum, name));
            if !fields.is_empty() {
                content.push_str("(");
                content.push_str(&fields_str);
                content.push_str(")");
            }
            content.push_str(&format!(" => AppError::{} {{\n", module.meta.target_variant));
            content.push_str(&format!("                code: {},\n", item.code));
            if !fields.is_empty() {
                content.push_str(&format!("                message_en: format!(\"{}\", {}),\n", item.en, fields_str));
                content.push_str(&format!("                message_cn: format!(\"{}\", {}),\n", item.zh, fields_str));
            } else {
                content.push_str(&format!("                message_en: \"{}\".to_string(),\n", item.en));
                content.push_str(&format!("                message_cn: \"{}\".to_string(),\n", item.zh));
            }
            content.push_str("            },\n");
        }
        content.push_str("        }\n");
        content.push_str("    }\n");
        content.push_str("}\n");

        fs::write(&file_path, content)?;
        println!("✅ 生成: {}", file_path.display());
        mod_lines.push(module_name.as_str());
    }

    let mut include_code = String::new();
    include_code += "// Auto-generated - DO NOT EDIT\n";
    include_code += "use build_errors::include_error_module;\n\n";
    for name in mod_lines {
        include_code += &format!("include_error_module!({});\n", name);
    }
    fs::write(out_dir.join("include_all_generated.rs"), include_code)?;
    println!("✅ 生成: {}", out_dir.join("include_all_generated.rs").display());
    Ok(())
}