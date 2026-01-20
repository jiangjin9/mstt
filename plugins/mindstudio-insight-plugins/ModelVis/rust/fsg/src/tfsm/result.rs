/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 * T-FSM Result structure for mining output
 */

use std::collections::HashMap;
use crate::gspan::models::dfs_code::DFSCode;
use crate::io::context::Context;
use crate::gspan::result::JSONResult;
use crate::io::output::{Structure, Instance, NodeId, EdgeIdInfo};
use smartstring::alias::String as SmartString;

/// Result from T-FSM mining containing frequent patterns and their embeddings
#[derive(Debug, Default, Clone)]
pub struct TFSMResult {
    /// Map of pattern ID to (DFSCode, support, embeddings count)
    patterns: HashMap<usize, PatternResult>,
    next_id: usize,
}

#[derive(Debug, Clone)]
pub struct PatternResult {
    pub dfs_code: DFSCode,
    pub fraction_score: f64,
    pub embedding_count: usize,
    pub embeddings: Vec<Vec<usize>>, // vertex mappings
}

impl TFSMResult {
    /// Create a new empty result
    pub fn new() -> Self {
        TFSMResult {
            patterns: HashMap::new(),
            next_id: 0,
        }
    }

    /// Add a frequent pattern to results
    pub fn add_pattern(&mut self, dfs_code: DFSCode, fraction_score: f64, embeddings: Vec<Vec<usize>>) {
        let embedding_count = embeddings.len();
        self.patterns.insert(self.next_id, PatternResult {
            dfs_code,
            fraction_score,
            embedding_count,
            embeddings,
        });
        self.next_id += 1;
    }

    /// Get the number of frequent patterns found
    pub fn pattern_count(&self) -> usize {
        self.patterns.len()
    }

    /// Get total number of embeddings across all patterns
    pub fn total_embeddings(&self) -> usize {
        self.patterns.values().map(|p| p.embedding_count).sum()
    }

    /// Get all patterns
    pub fn get_patterns(&self) -> &HashMap<usize, PatternResult> {
        &self.patterns
    }

    /// Convert to JSON result format for API/UI compatibility
    pub fn to_json_results(&self, context: &Context) -> Vec<JSONResult> {
        use rayon::prelude::*;
        
        let patterns: Vec<_> = self.patterns.values().enumerate().collect();
        
        patterns.into_par_iter().map(|(idx, pattern)| {
            let optype_struct: SmartString = if !pattern.dfs_code.dfs_vec.is_empty() {
                let mut labels: smallvec::SmallVec<[usize; 16]> = smallvec::SmallVec::new();
                for dfs in &pattern.dfs_code.dfs_vec {
                    if dfs.from_label != usize::MAX && !labels.contains(&dfs.from_label) {
                        labels.push(dfs.from_label);
                    }
                    if dfs.to_label != usize::MAX && !labels.contains(&dfs.to_label) {
                        labels.push(dfs.to_label);
                    }
                }
                labels.iter()
                    .filter_map(|&label| context.opkey_op.get(&label))
                    .cloned()
                    .collect::<Vec<SmartString>>()
                    .join(",")
                    .into()
            } else {
                SmartString::new()
            };
            
            let total_count = pattern.embeddings.len();
            // NOTE: This limit is for UI display purposes only, not an algorithm limitation.
            // The algorithm correctly finds and stores ALL embeddings for each pattern.
            // We limit the display to 5 embeddings per pattern to keep the UI response
            // size manageable. The actual embedding_count reflects the true total.
            let limit = 5;
            let display_count = total_count.min(limit);

            let mut instances: Vec<Instance> = Vec::with_capacity(display_count);
            
            for embedding in pattern.embeddings.iter().take(limit) {
                let mut node_ids: Vec<NodeId> = Vec::with_capacity(embedding.len());
                
                for &v in embedding {
                    if let Some(name) = context.key_name.get(&v) {
                        node_ids.push(NodeId {
                            gid: 0,
                            nid: name.clone(),
                        });
                    }
                }
                
                let mut edges: Vec<EdgeIdInfo> = Vec::with_capacity(pattern.dfs_code.dfs_vec.len());
                
                for dfs in &pattern.dfs_code.dfs_vec {
                    if dfs.from < embedding.len() && dfs.to < embedding.len() {
                        let from_v = embedding[dfs.from];
                        let to_v = embedding[dfs.to];
                        if let (Some(from_name), Some(to_name)) = 
                            (context.key_name.get(&from_v), context.key_name.get(&to_v)) 
                        {
                            edges.push(EdgeIdInfo {
                                from: from_name.clone(),
                                to: to_name.clone(),
                            });
                        }
                    }
                }
                
                instances.push(Instance {
                    node_num: node_ids.len(),
                    node_ids,
                    edges,
                });
            }
            
            JSONResult {
                optype_struct,
                between_sup: 0,
                inner_min_sup: total_count.min(1),
                inner_max_sup: total_count,
                total: total_count,
                structure: Structure { tid: idx, vertices: vec![], edges: vec![] },
                instances,
            }
        }).collect()
    }

    /// Merge another result into this one
    pub fn merge(&mut self, other: TFSMResult) {
        for (_, pattern) in other.patterns {
            self.add_pattern(pattern.dfs_code, pattern.fraction_score, pattern.embeddings);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::gspan::models::dfs::DFS;

    #[test]
    fn test_result_new() {
        let result = TFSMResult::new();
        assert_eq!(result.pattern_count(), 0);
        assert_eq!(result.total_embeddings(), 0);
    }

    #[test]
    fn test_add_pattern() {
        let mut result = TFSMResult::new();
        let dfs_code = DFSCode::new();
        result.add_pattern(dfs_code, 0.5, vec![vec![0, 1], vec![2, 3]]);
        
        assert_eq!(result.pattern_count(), 1);
        assert_eq!(result.total_embeddings(), 2);
    }
}
