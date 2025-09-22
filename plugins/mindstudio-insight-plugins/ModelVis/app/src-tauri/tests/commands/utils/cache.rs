/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
pub mod cache_tests {
    use std::{env, fs};
    use std::time::SystemTime;
    use parser::parse_bin;
    use visualization_lib::commands::layout_bin::layout_model;
    use visualization_lib::commands::utils::cache::{get_cache_root, get_graph_cache_dir, get_subgraph_layout_cache_path, load_subgraph_layout, save_subgraph_layout, scan_cache_directory, LayoutCacheEntry};

    #[test]
    fn serialize_test() {
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let dot_path = current_dir.join(r#"tests\data\test.dot"#);
        let path = dot_path.to_str().expect("Failed to get current directory");
        let cache_path = current_dir.join(r#"tests\data\cache"#);
        
        let model = parse_bin(path).unwrap();
        let (nodes, edges, clusters) = layout_model(&model);
        println!("> encode v:{}, e:{}", nodes.len(), edges.len());

        let name = &model.name.clone();
        let result = LayoutCacheEntry {
            nodes,
            edges,
            clusters,
            create_at: SystemTime::now(),
        };

        let graph_dir = get_graph_cache_dir(path).unwrap();
        let cache_file = get_subgraph_layout_cache_path(&graph_dir, name);
        save_subgraph_layout(&cache_file, &result).unwrap();

        let cache = load_subgraph_layout(&cache_file).unwrap();
        if let Some(cache) = cache {
            println!("> decode v:{}, e:{}", cache.nodes.len(), cache.edges.len());
            // 比较 nodes
            assert_eq!(result.nodes.len(), cache.nodes.len(), "Nodes length mismatch");
            for (i, (a, b)) in result.nodes.iter().zip(cache.nodes.iter()).enumerate() {
                assert_eq!(format!("{:?}", a), format!("{:?}", b), "Bincode roundtrip failed for node at index {}", i);
            }

            // 比较 edges
            assert_eq!(result.edges.len(), cache.edges.len(), "Edges length mismatch");
            for (i, (a, b)) in result.edges.iter().zip(cache.edges.iter()).enumerate() {
                assert_eq!(format!("{:?}", a), format!("{:?}", b), "Bincode roundtrip failed for edge at index {}", i);
            }

            // 比较 clusters
            assert_eq!(result.clusters.len(), cache.clusters.len(), "Clusters length mismatch");
            for (i, (a, b)) in result.clusters.iter().zip(cache.clusters.iter()).enumerate() {
                assert_eq!(format!("{:?}", a), format!("{:?}", b), "Bincode roundtrip failed for cluster at index {}", i);
            }
        }
        
        if let Err(e) = fs::remove_dir_all(&cache_path) {
            eprintln!("Warning: Failed to remove cache dir: {:?}", e);
        }
    }

    #[test]
    fn scan_test() {
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let dot_path = current_dir.join(r#"tests\data\test.dot"#);
        let path = dot_path.to_str().expect("Failed to get current directory");
        let cache_path = current_dir.join(r#"tests\data\cache"#);

        let model = parse_bin(path).unwrap();
        let (nodes, edges, clusters) = layout_model(&model);
        println!("> encode v:{}, e:{}", nodes.len(), edges.len());

        let name = &model.name.clone();
        let result = LayoutCacheEntry {
            nodes,
            edges,
            clusters,
            create_at: SystemTime::now(),
        };

        let cache_root = get_cache_root(path);
        let graph_dir = get_graph_cache_dir(path).unwrap();
        let cache_file = get_subgraph_layout_cache_path(&graph_dir, name);
        save_subgraph_layout(&cache_file, &result).unwrap();

        let cached_files = scan_cache_directory(cache_root).expect("scan error");
        
        assert_eq!(cached_files.len(), 1);
        assert_eq!(graph_dir.file_name().unwrap(), cached_files[0].0.as_str());

        if let Err(e) = fs::remove_dir_all(&cache_path) {
            eprintln!("Warning: Failed to remove cache dir: {:?}", e);
        }
    }
}