/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 * Checkpoint-Aware Subgraph Isomorphism Matcher
 */

use std::time::{Duration, Instant};
use smallvec::{SmallVec, smallvec};
use crate::gspan::models::{dfs_code::DFSCode, graph::Graph};
use super::task::{Checkpoint, MatchResult, StackFrame};


/// Execute a MATCH task: check pattern P in graph G starting at root_vertex
pub fn match_pattern(
    pattern: &DFSCode,
    graph: &Graph,
    root_vertex: usize,
    checkpoint: Option<Checkpoint>,
    timeout: Duration,
) -> MatchResult {
    let start_time = Instant::now();
    let pattern_edges = &pattern.dfs_vec;
    let num_pattern_edges = pattern_edges.len();
    
    if num_pattern_edges == 0 {
        return MatchResult::NotFound;
    }
    
    // Store found embeddings
    let mut found_embeddings: Vec<Vec<usize>> = Vec::new();
    let mut partial_score = 0.0;
    
        // Initialize stack
        let mut stack: Vec<StackFrame>;
        
        if let Some(cp) = checkpoint {
            stack = cp.stack;
            partial_score = cp.partial_score;
        } else {
            // Initial state: match first edge starting from root_vertex
            let first_dfs = &pattern_edges[0];
            
            // Check if root_vertex label matches from_label
            let root_label = graph.vertices[root_vertex].label;
            if root_label != first_dfs.from_label {
                return MatchResult::NotFound;
            }
    
            // Find candidates for the 'to' vertex
            let mut candidates: SmallVec<[usize; 8]> = SmallVec::new();
            for edge in &graph.vertices[root_vertex].edges {
                // Check edge label
                if edge.e_label != first_dfs.e_label { continue; }
                
                // Check neighbor vertex label
                if graph.vertices[edge.to].label != first_dfs.to_label { continue; }
                
                // Avoid self-loop
                if edge.to == root_vertex { continue; }
    
                candidates.push(edge.to);
            }
    
            if candidates.is_empty() {
                return MatchResult::NotFound;
            }
    
            let mut initial_mapping = super::task::FastMapping::new();
            initial_mapping.push(root_vertex);
    
            stack = vec![StackFrame {
                edge_index: 0,
                mapping: initial_mapping,
                candidates,
            }];
        }
    
        // Main DFS Loop
        while let Some(mut frame) = stack.pop() {
            // Check timeout periodically
            if start_time.elapsed() > timeout {
                stack.push(frame);
                return MatchResult::Timeout {
                    checkpoint: Checkpoint { stack, partial_score }
                };
            }
    
            // Get next candidate
            if let Some(candidate) = frame.candidates.pop() {
                // If frame has more candidates, push it back
                let has_more = !frame.candidates.is_empty();
                let edge_index = frame.edge_index;
                
                // FastMapping is Copy, so we don't need explicit clones or moves
                let mut next_mapping = frame.mapping;
                if has_more {
                    stack.push(frame);
                }
    
                let current_dfs = &pattern_edges[edge_index];
                
                // Forward edge: to_node is new (to == mapping.len())
                if current_dfs.to == next_mapping.len {
                    // Check candidate is not already used
                    if next_mapping.contains(candidate) {
                        continue;
                    }
                    
                    next_mapping.push(candidate);
                    
                    // If last edge, record embedding
                    if edge_index == num_pattern_edges - 1 {
                        found_embeddings.push(next_mapping.to_vec());
                    } else {
                        // Prepare next edge
                        let next_idx = edge_index + 1;
                        let next_dfs = &pattern_edges[next_idx];
                        
                        if next_dfs.to == next_mapping.len {
                            // Forward edge: find candidates
                            let u_data = next_mapping.data[next_dfs.from];
                            let mut next_candidates: SmallVec<[usize; 8]> = SmallVec::new();
                            
                            for edge in &graph.vertices[u_data].edges {
                                if edge.e_label != next_dfs.e_label { continue; }
                                if graph.vertices[edge.to].label != next_dfs.to_label { continue; }
                                next_candidates.push(edge.to);
                            }
                            
                            if !next_candidates.is_empty() {
                                stack.push(StackFrame {
                                    edge_index: next_idx,
                                    mapping: next_mapping,
                                    candidates: next_candidates,
                                });
                            }
                        } else {
                            // Backward edge: verify existence
                            let u_data = next_mapping.data[next_dfs.from];
                            let v_data = next_mapping.data[next_dfs.to];
                            
                            let exists = graph.vertices[u_data].edges.iter()
                                .any(|e| e.e_label == next_dfs.e_label && e.to == v_data);
                            
                            if exists {
                                if next_idx == num_pattern_edges - 1 {
                                    found_embeddings.push(next_mapping.to_vec());
                                } else {
                                    // Continue with dummy candidate
                                    stack.push(StackFrame {
                                        edge_index: next_idx + 1,
                                        mapping: next_mapping,
                                        candidates: smallvec![0],
                                    });
                                }
                            }
                        }
                    }
                } else {
                    // Backward edge at current level
                    if edge_index == num_pattern_edges - 1 {
                        found_embeddings.push(next_mapping.to_vec());
                    } else {
                        let next_idx = edge_index + 1;
                        let next_dfs = &pattern_edges[next_idx];
                        
                        if next_dfs.to == next_mapping.len {
                            let u_data = next_mapping.data[next_dfs.from];
                            let mut next_candidates: SmallVec<[usize; 8]> = SmallVec::new();
                            for edge in &graph.vertices[u_data].edges {
                                if edge.e_label != next_dfs.e_label { continue; }
                                if graph.vertices[edge.to].label != next_dfs.to_label { continue; }
                                next_candidates.push(edge.to);
                            }
                            if !next_candidates.is_empty() {
                                stack.push(StackFrame {
                                    edge_index: next_idx,
                                    mapping: next_mapping,
                                    candidates: next_candidates,
                                });
                            }
                        } else {
                            let u_data = next_mapping.data[next_dfs.from];
                            let v_data = next_mapping.data[next_dfs.to];
                            let exists = graph.vertices[u_data].edges.iter()
                                .any(|e| e.e_label == next_dfs.e_label && e.to == v_data);
                            if exists {
                                stack.push(StackFrame {
                                    edge_index: next_idx,
                                    mapping: next_mapping,
                                    candidates: smallvec![0],
                                });
                            }
                        }
                    }
                }
            }
        }

    if found_embeddings.is_empty() {
        MatchResult::NotFound
    } else {
        MatchResult::Complete {
            fractional_contribution: 0.0, // Computed globally in EVALUATE
            embeddings: found_embeddings,
        }
    }
}
