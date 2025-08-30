/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;
use anyhow::Result;
use std::fs;
use std::path::Path;
use super::{ModuleMap};

pub fn load_all_errors(errors_dir: &Path) -> Result<ModuleMap> {
    let mut modules = HashMap::new();

    for entry in fs::read_dir(errors_dir)? {
        let entry = entry?;
        let path = entry.path();

        if is_yaml_file(&path) {
            let module_name = match path.file_stem().and_then(|s| s.to_str()) {
                Some(name) => name.to_string(),
                _ => continue,
            };
            let yaml_content = fs::read_to_string(&path)?;
            modules.insert(module_name, serde_yaml::from_str(&yaml_content)
                .map_err(|e| anyhow::anyhow!("Invalid format in {}: {}", &path.display(), e))?);
        }
    }

    Ok(modules)
}

fn is_yaml_file(path: &Path) -> bool {
    matches!(path.extension().and_then(|s| s.to_str()),
        Some("yaml") | Some("yml"))
}