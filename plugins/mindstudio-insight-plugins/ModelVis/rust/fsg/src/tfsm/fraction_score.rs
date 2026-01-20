/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 * Fraction-Score: Anti-Monotonic Support Metric for Single Large Graph FSM
 * 
 * Unlike MNI which breaks anti-monotonicity on big graphs,
 * Fraction-Score ensures: FS(P_super) <= FS(P_sub)
 * This enables safe pruning of infrequent branches.
 * 
 * Key insight: Overlapping embeddings contribute fractionally based on
 * how many patterns they are shared with.
 */

use std::collections::HashMap;
use rustc_hash::FxHashSet;

/// Compute the fractional contribution of a single MATCH result
/// 
/// For each embedding found, compute its fractional contribution based on
/// how many vertices are shared with other embeddings.
/// 
/// # Arguments
/// * `embeddings` - List of embeddings (vertex mappings) found for pattern
/// * `vertex_usage` - Shared counter of how many times each data vertex is used
/// 
/// # Returns
/// The fractional contribution Δ(v_i, P) for this match
pub fn compute_fractional_contribution(
    embeddings: &[Vec<usize>],
    vertex_counts: &HashMap<usize, usize>,
) -> f64 {
    if embeddings.is_empty() {
        return 0.0;
    }

    let mut total_contribution = 0.0;

    for embedding in embeddings {
        // For each vertex in the embedding, compute its fractional contribution
        // based on how many embeddings share this vertex
        let mut embedding_contribution = 0.0;
        for &vertex in embedding {
            let usage_count = vertex_counts.get(&vertex).copied().unwrap_or(1);
            // Each vertex contributes 1/usage_count to this embedding
            embedding_contribution += 1.0 / (usage_count as f64);
        }
        // Average contribution per vertex in this embedding
        if !embedding.is_empty() {
            total_contribution += embedding_contribution / (embedding.len() as f64);
        }
    }

    total_contribution
}

/// Aggregate Fraction-Score from all completed MATCH tasks
/// 
/// # Arguments
/// * `contributions` - List of fractional contributions from each MATCH task
/// 
/// # Returns
/// Total Fraction-Score FS(P)
pub fn aggregate_fraction_score(contributions: &[f64]) -> f64 {
    contributions.iter().sum()
}

/// Build vertex usage counts from a set of embeddings
/// 
/// Counts how many embeddings each data vertex participates in.
/// Used to normalize fractional contributions.
pub fn build_vertex_counts(embeddings: &[Vec<usize>]) -> HashMap<usize, usize> {
    let mut counts = HashMap::new();
    for embedding in embeddings {
        for &vertex in embedding {
            *counts.entry(vertex).or_insert(0) += 1;
        }
    }
    counts
}

/// Compute MNI-style support (for comparison with gSpan)
/// Returns the minimum number of images across all pattern vertices
pub fn compute_mni_support(embeddings: &[Vec<usize>], pattern_size: usize) -> usize {
    if embeddings.is_empty() || pattern_size == 0 {
        return 0;
    }

    // For each pattern vertex position, collect unique data vertices mapped to it
    let mut vertex_images: Vec<FxHashSet<usize>> = vec![FxHashSet::default(); pattern_size];
    
    for embedding in embeddings {
        for (pos, &data_vertex) in embedding.iter().enumerate() {
            if pos < pattern_size {
                vertex_images[pos].insert(data_vertex);
            }
        }
    }

    // MNI = minimum across all positions
    vertex_images.iter().map(|set| set.len()).min().unwrap_or(0)
}

/// Check if Fraction-Score passes threshold (pattern is frequent)
pub fn is_frequent(fraction_score: f64, threshold: f64) -> bool {
    fraction_score >= threshold
}

/// Convert MNI threshold to approximate Fraction-Score threshold
/// Since FS tends to be lower than MNI, we use a scaling factor
pub fn mni_to_fs_threshold(mni_threshold: usize, _graph_size: usize) -> f64 {
    // Heuristic: FS threshold ≈ MNI threshold * scaling factor
    // A pattern with MNI=k typically has FS around k (for non-overlapping embeddings)
    // For heavily overlapping patterns, FS will be lower
    mni_threshold as f64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_non_overlapping_embeddings() {
        // Two embeddings with no vertex overlap
        let embeddings = vec![
            vec![0, 1],
            vec![2, 3],
        ];
        
        let counts = build_vertex_counts(&embeddings);
        let contribution = compute_fractional_contribution(&embeddings, &counts);
        
        // Each vertex used once, so contribution should be 2.0 (1.0 per embedding)
        assert!((contribution - 2.0).abs() < 0.0001);
    }

    #[test]
    fn test_overlapping_embeddings() {
        // Two embeddings sharing vertex 1
        let embeddings = vec![
            vec![0, 1],
            vec![1, 2],
        ];
        
        let counts = build_vertex_counts(&embeddings);
        let contribution = compute_fractional_contribution(&embeddings, &counts);
        
        // Vertex 1 is shared, so its contribution is halved
        // First embedding: (1/1 + 1/2) / 2 = 0.75
        // Second embedding: (1/2 + 1/1) / 2 = 0.75
        // Total: 1.5
        assert!((contribution - 1.5).abs() < 0.0001);
    }

    #[test]
    fn test_mni_support() {
        let embeddings = vec![
            vec![0, 1, 2],
            vec![0, 3, 4],
            vec![5, 1, 6],
        ];
        
        let mni = compute_mni_support(&embeddings, 3);
        // Position 0: {0, 5} = 2
        // Position 1: {1, 3} = 2  
        // Position 2: {2, 4, 6} = 3
        // MNI = min(2, 2, 3) = 2
        assert_eq!(mni, 2);
    }

    #[test]
    fn test_empty_embeddings() {
        let embeddings: Vec<Vec<usize>> = vec![];
        let counts = build_vertex_counts(&embeddings);
        let contribution = compute_fractional_contribution(&embeddings, &counts);
        assert_eq!(contribution, 0.0);
    }

    #[test]
    fn test_aggregate() {
        let contributions = vec![0.5, 0.75, 1.0, 0.25];
        let total = aggregate_fraction_score(&contributions);
        assert!((total - 2.5).abs() < 0.0001);
    }
}
