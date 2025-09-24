/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::fs;
use blake3::Hasher;
use std::fs::{File, OpenOptions};
use std::io::Read;
use std::path::{Path, PathBuf};
use anyhow::{anyhow, Result};
use std::time::SystemTime;
use bincode::{Decode, Encode};
use crate::commands::layout_bin::{RenderEdge, RenderNode, RenderPolygon};
use crate::errors::app_error::AppResult;

#[derive(Encode, Decode, Debug, Clone)]
pub struct LayoutCacheEntry {
    pub nodes: Vec<RenderNode>,
    pub edges: Vec<RenderEdge>,
    pub clusters: Vec<RenderPolygon>,
    pub create_at: SystemTime,
}

/// 生成缓存键：{filename}_{前16位hash}_{最后修改时间}
fn generate_cache_dirname<P: AsRef<Path>>(file_path: P) -> Result<String> {
    let path = file_path.as_ref();

    // 提取文件名（你保证路径有效，所以直接 unwrap）
    let filename = path.file_name().unwrap().to_string_lossy().into_owned();

    // 计算哈希 + 获取修改时间
    let checksum = calculate_blake3_checksum(path)?;
    let last_modified = get_last_modified_time(path)?;

    // 截取前16个字符哈希
    let short_hash = &checksum[..16];

    // 返回格式化缓存键
    Ok(format!("{}_{}_{}", filename, short_hash, last_modified))
}

/// 获取文件最后修改时间（Unix 时间戳，秒）
fn get_last_modified_time<P: AsRef<Path>>(path: P) -> Result<u64> {
    let metadata = std::fs::metadata(path)?;
    let modified = metadata.modified()?;
    let timestamp = modified.duration_since(SystemTime::UNIX_EPOCH)?.as_secs();
    Ok(timestamp)
}

/// 计算大文件的 BLAKE3 哈希（同步阻塞，适合大文件）
fn calculate_blake3_checksum<P: AsRef<Path>>(path: P) -> Result<String> {
    let mut file = File::open(path)?;
    let mut hasher = Hasher::new();
    let mut buffer = [0; 128 * 1024]; // 128KB 缓冲区，高效读取大文件

    loop {
        let count = file.read(&mut buffer)?;
        if count == 0 {
            break;
        }
        hasher.update(&buffer[..count]);
    }

    let hash = hasher.finalize();
    Ok(format!("{}", hash)) // 返回 64 字符十六进制字符串
}

/// 获取缓存目录
pub fn get_cache_root<P: AsRef<Path>>(
    graph_file_path: P,
) -> PathBuf {
    graph_file_path.as_ref()
        .parent().unwrap_or_else(|| Path::new(".")).join("cache")
}

pub fn scan_cache_directory<P: AsRef<Path>>(cache_dir: P) -> AppResult<Vec<(String, PathBuf)>> {
    if !cache_dir.as_ref().exists() {
        return Ok(Vec::new()); // 目录不存在，返回空列表
    }

    let mut entries = Vec::new();

    for entry in fs::read_dir(cache_dir.as_ref())
        .map_err(|e| anyhow!(format!("Cannot read cache dir {}: {}", cache_dir.as_ref().display(), e)))?
    {
        let entry = entry.map_err(|e| anyhow!(format!("Fail to read entry: {}", e)))?;
        let path = entry.path();

        if path.is_dir() {
            if let Some(dir_name) = path.file_name().and_then(|s| s.to_str()) {
                entries.push((dir_name.to_string(), path));
            }
        }
    }

    Ok(entries)
}

/// 获取图的缓存文件的完整路径
pub fn get_graph_cache_dir<P: AsRef<Path>>(
    graph_file_path: P,
) -> AppResult<PathBuf> {
    let cache_root = get_cache_root(&graph_file_path);
    let dirname = generate_cache_dirname(&graph_file_path)?;
    let dir_path = cache_root.join(dirname);

    // 确保缓存目录存在
    fs::create_dir_all(&dir_path)
        .map_err(|e| anyhow!("create cache dir failed! {}", e))?;

    Ok(dir_path)
}

pub fn get_subgraph_layout_cache_path(graph_dir: &PathBuf, subgraph_id: &str) -> PathBuf {
    graph_dir.join(format!("layout_{}.bin", subgraph_id))
}

/// 保存子图布局到缓存文件
pub fn save_subgraph_layout(
    cache_path: &PathBuf,
    layout: &LayoutCacheEntry,
) -> Result<()> {
    {
        let mut file = OpenOptions::new()
            .write(true)     // 允许写入
            .create(true)    // 不存在时创建
            .truncate(true)  // 存在时清空（覆盖）
            .open(&cache_path)?;

        bincode::encode_into_std_write(layout, &mut file, bincode::config::standard())?;
    }

    Ok(())
}

/// 尝试加载子图布局（如果文件不存在，返回 None）
pub fn load_subgraph_layout(
    cache_path: &PathBuf,
) -> Result<Option<LayoutCacheEntry>> {
    if !cache_path.exists() {
        return Ok(None);
    }

    let mut file = File::open(&cache_path)?;
    let layout: LayoutCacheEntry = bincode::decode_from_std_read(&mut file, bincode::config::standard())?;
    drop(file);

    Ok(Some(layout))
}