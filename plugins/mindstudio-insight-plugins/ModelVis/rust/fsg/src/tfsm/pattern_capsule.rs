/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 * Pattern Capsule: Encapsulates pattern state with minimal memory footprint
 * 
 * Key features:
 * - Thread-safe accumulated Fraction-Score
 * - Atomic domain index for parallel MATCH task generation
 * - Status tracking for pruning decisions
 */

use std::sync::atomic::{AtomicU64, AtomicUsize, AtomicU8, Ordering};
use crate::gspan::models::dfs_code::DFSCode;

/// Pattern status in the mining pipeline
#[repr(u8)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PatternStatus {
    /// Pattern is being evaluated (MATCH tasks in progress)
    Pending = 0,
    /// Pattern passed threshold, marked as frequent
    Frequent = 1,
    /// Pattern below threshold, branch pruned
    Pruned = 2,
    /// All domain vertices processed, ready for evaluation
    Complete = 3,
}

impl From<u8> for PatternStatus {
    fn from(v: u8) -> Self {
        match v {
            0 => PatternStatus::Pending,
            1 => PatternStatus::Frequent,
            2 => PatternStatus::Pruned,
            3 => PatternStatus::Complete,
            _ => PatternStatus::Pending,
        }
    }
}

/// Pattern Capsule (S_P) encapsulating pattern and context for parallel processing
/// 
/// From T-FSM paper:
/// - Holds pattern P and its canonical DFS code
/// - Tracks accumulated Fraction-Score from completed MATCH tasks
/// - Maintains pointer to next candidate vertex in domain D(u)
#[derive(Debug)]
pub struct PatternCapsule {
    /// Unique pattern identifier
    pub pattern_id: usize,
    
    /// Canonical DFS code representation of pattern
    pub dfs_code: DFSCode,
    
    /// Accumulated Fraction-Score (stored as u64 bits for atomic ops)
    /// Use `get_fraction_score()` and `add_fraction_score()` for access
    accumulated_fs: AtomicU64,
    
    /// Index of next vertex in domain D(u) to process (v_next)
    pub domain_index: AtomicUsize,
    
    /// Total size of domain D(u) for this pattern's root vertex
    pub domain_size: usize,
    
    /// Current status of pattern evaluation
    status: AtomicU8,
    
    /// Number of completed MATCH tasks
    completed_tasks: AtomicUsize,
}

impl PatternCapsule {
    /// Create a new Pattern Capsule
    /// 
    /// # Arguments
    /// * `pattern_id` - Unique identifier for this pattern
    /// * `dfs_code` - Canonical DFS code of the pattern
    /// * `domain_size` - Number of candidate vertices in D(u)
    pub fn new(pattern_id: usize, dfs_code: DFSCode, domain_size: usize) -> Self {
        PatternCapsule {
            pattern_id,
            dfs_code,
            accumulated_fs: AtomicU64::new(0),
            domain_index: AtomicUsize::new(0),
            domain_size,
            status: AtomicU8::new(PatternStatus::Pending as u8),
            completed_tasks: AtomicUsize::new(0),
        }
    }

    /// Get the current accumulated Fraction-Score
    pub fn get_fraction_score(&self) -> f64 {
        let bits = self.accumulated_fs.load(Ordering::Acquire);
        f64::from_bits(bits)
    }

    /// Add a fractional contribution to the accumulated score (thread-safe)
    /// Uses compare-and-swap loop for atomic floating-point addition
    pub fn add_fraction_score(&self, delta: f64) {
        loop {
            let current_bits = self.accumulated_fs.load(Ordering::Acquire);
            let current = f64::from_bits(current_bits);
            let new_value = current + delta;
            let new_bits = new_value.to_bits();
            
            match self.accumulated_fs.compare_exchange_weak(
                current_bits,
                new_bits,
                Ordering::Release,
                Ordering::Relaxed,
            ) {
                Ok(_) => break,
                Err(_) => continue, // Retry on contention
            }
        }
    }

    /// Get next domain index and increment atomically
    /// Returns None if all domain vertices have been assigned
    pub fn next_domain_vertex(&self) -> Option<usize> {
        let idx = self.domain_index.fetch_add(1, Ordering::AcqRel);
        if idx < self.domain_size {
            Some(idx)
        } else {
            None
        }
    }

    /// Mark a MATCH task as completed, returns true if all tasks done
    pub fn complete_task(&self) -> bool {
        let completed = self.completed_tasks.fetch_add(1, Ordering::AcqRel) + 1;
        completed == self.domain_size
    }

    /// Get current pattern status
    pub fn get_status(&self) -> PatternStatus {
        PatternStatus::from(self.status.load(Ordering::Acquire))
    }

    /// Set pattern status (thread-safe)
    pub fn set_status(&self, status: PatternStatus) {
        self.status.store(status as u8, Ordering::Release);
    }

    /// Check if pattern has enough support (above threshold)
    pub fn is_frequent(&self, threshold: f64) -> bool {
        self.get_fraction_score() >= threshold
    }

    /// Get number of pattern vertices
    pub fn vertex_count(&self) -> usize {
        self.dfs_code.count_node()
    }
}

// SAFETY: PatternCapsule is safe to send and share across threads because:
// - All mutable state uses atomic operations (AtomicU64, AtomicUsize, AtomicU8)
// - DFSCode is immutable after construction and contains only primitive types
// - pattern_id and domain_size are immutable after construction
unsafe impl Send for PatternCapsule {}
unsafe impl Sync for PatternCapsule {}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_pattern_capsule_new() {
        let capsule = PatternCapsule::new(0, DFSCode::new(), 100);
        assert_eq!(capsule.pattern_id, 0);
        assert_eq!(capsule.domain_size, 100);
        assert_eq!(capsule.get_fraction_score(), 0.0);
        assert_eq!(capsule.get_status(), PatternStatus::Pending);
    }

    #[test]
    fn test_fraction_score_accumulation() {
        let capsule = PatternCapsule::new(0, DFSCode::new(), 10);
        
        capsule.add_fraction_score(0.25);
        capsule.add_fraction_score(0.25);
        capsule.add_fraction_score(0.5);
        
        let score = capsule.get_fraction_score();
        assert!((score - 1.0).abs() < 0.0001);
    }

    #[test]
    fn test_domain_iteration() {
        let capsule = PatternCapsule::new(0, DFSCode::new(), 3);
        
        assert_eq!(capsule.next_domain_vertex(), Some(0));
        assert_eq!(capsule.next_domain_vertex(), Some(1));
        assert_eq!(capsule.next_domain_vertex(), Some(2));
        assert_eq!(capsule.next_domain_vertex(), None);
    }

    #[test]
    fn test_status_transitions() {
        let capsule = PatternCapsule::new(0, DFSCode::new(), 10);
        
        assert_eq!(capsule.get_status(), PatternStatus::Pending);
        capsule.set_status(PatternStatus::Frequent);
        assert_eq!(capsule.get_status(), PatternStatus::Frequent);
    }
}
