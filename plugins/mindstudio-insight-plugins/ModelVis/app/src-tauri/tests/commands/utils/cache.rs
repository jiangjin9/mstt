/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
#[cfg(test)]
pub mod cache_tests {
    use std::{env, fs};
    use std::time::SystemTime;
    use parser::parse_bin;
    use visualization_lib::commands::utils::elk::{RenderEdge, RenderNode};
    use visualization_lib::commands::utils::cache::{get_graph_cache_dir, get_subgraph_layout_cache_path, load_subgraph_layout, save_subgraph_layout, LayoutCacheEntry};

    #[test]
    fn serialize_test() {
        let current_dir = env::current_dir().expect("Failed to get current directory");
        let dot_path = current_dir.join(r#"tests\data\test.dot"#);
        let path = dot_path.to_str().expect("Failed to get current directory");
        let cache_path = current_dir.join(r#"tests\data\modelvis_cache"#);
        
        let model = parse_bin(path).unwrap();
        println!("> encode v:{}, e:{}", model.nodes.len(), model.edges.len());

        let name = &model.name.clone();
        let result = LayoutCacheEntry {
            nodes: model.nodes.into_iter().map(|(_, v)| {
                RenderNode {
                    id: v.name,
                    x: 0,
                    y: 0,
                    width: 30,
                    height: 10,
                    opType: v.opType,
                }
            }).collect(),
            edges: model.edges.into_iter().map(|(f, t)| {
                RenderEdge {
                    source: f,
                    target: t,
                    points: vec![],
                    x: 0,
                    y: 0,
                    width: 30,
                    height: 10,
                    path: smartstring::alias::String::from(""),
                }
            }).collect(),
            clusters: vec![],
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
}