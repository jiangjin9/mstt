use std::fs;
use std::path::PathBuf;
use ahash::{HashMap, HashMapExt};
use anyhow::anyhow;
use crate::commands::utils::cache::{get_cache_root, scan_cache_directory};
use crate::commands::utils::check_path;
use crate::errors::app_error::AppResult;

#[tauri::command]
pub fn update_active_cache_list(active_paths: Vec<&str>) -> AppResult<()> {
    let mut cache_root_map = HashMap::new();
    for path in active_paths.into_iter() {
        check_path(path)?;

        let cache_dir = get_cache_root(path);
        cache_root_map.entry(cache_dir)
            .or_insert(vec![])
            .push(path);
    }

    for (dir, active_paths) in cache_root_map.into_iter() {
        let cached_graph_dirs = scan_cache_directory(&dir)?;
        // 找出需要删除的文件（不在活跃列表中）
        let dirs_to_remove: Vec<PathBuf> = cached_graph_dirs
            .into_iter()
            .filter(|(hash, _)| !active_paths.contains(&hash.as_str()))
            .map(|(_, path)| path)
            .collect();
        // 删除旧缓存
        for dir_path in &dirs_to_remove {
            if let Err(e) = fs::remove_dir_all(dir_path) {
                return Err(anyhow!(format!("Fail to remove cache dir {}: {}", dir_path.display(), e)).into());
            }
        }
    }

    Ok(())
}

