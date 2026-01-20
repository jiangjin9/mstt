/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 * Atomic Task Definitions for T-FSM Pipeline
 * 
 * Three types of tasks:
 * - MATCH: Check subgraph isomorphism for one candidate vertex
 * - EVALUATE: Aggregate Fraction-Score and determine frequency
 * - EXTEND: Generate child patterns via rightmost-path extension
 */

use std::sync::Arc;
use std::time::Duration;
use smallvec::{SmallVec, smallvec};
use crate::gspan::models::dfs_code::DFSCode;
use super::pattern_capsule::PatternCapsule;

/// Stack-allocated vertex mapping to avoid heap allocations in the matcher's inner loops.
/// Max size 16 covers all practical patterns in the benchmark (max_nodes <= 10).
/// Uses a u64 bitmap for O(1) contains() check (supports vertex IDs up to 63).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct FastMapping {
    pub data: [usize; 16],
    pub len: usize,
    /// Bitmap for O(1) contains check - bit i is set if vertex i is in mapping
    /// Supports vertex IDs 0-63. For larger IDs, falls back to linear scan.
    bitmap: u64,
}

impl FastMapping {
    pub fn new() -> Self {
        FastMapping {
            data: [0; 16],
            len: 0,
            bitmap: 0,
        }
    }

    pub fn from_vec(v: &[usize]) -> Self {
        let mut fm = Self::new();
        fm.len = v.len().min(16);
        for i in 0..fm.len {
            fm.data[i] = v[i];
            if v[i] < 64 {
                fm.bitmap |= 1u64 << v[i];
            }
        }
        fm
    }

    pub fn to_vec(&self) -> Vec<usize> {
        self.data[0..self.len].to_vec()
    }

    pub fn push(&mut self, val: usize) {
        if self.len < 16 {
            self.data[self.len] = val;
            self.len += 1;
            // Update bitmap for O(1) contains
            if val < 64 {
                self.bitmap |= 1u64 << val;
            }
        }
    }

    /// O(1) contains check using bitmap for vertex IDs < 64
    /// Falls back to O(n) linear scan for larger IDs
    #[inline(always)]
    pub fn contains(&self, val: usize) -> bool {
        if val < 64 {
            // O(1) bitmap check
            (self.bitmap & (1u64 << val)) != 0
        } else {
            // Fallback for large vertex IDs (rare in practice)
            for i in 0..self.len {
                if self.data[i] == val {
                    return true;
                }
            }
            false
        }
    }
}

/// Frame in the DFS search stack
#[derive(Debug, Clone)]
pub struct StackFrame {
    /// Index of the edge in DFSCode we are trying to match
    pub edge_index: usize,
    /// Current partial mapping (pattern_idx -> data_idx)
    pub mapping: FastMapping,
    /// Remaining candidate vertices - SmallVec avoids heap allocation for small sets
    pub candidates: SmallVec<[usize; 8]>,
}

/// Checkpoint state for resumable MATCH operations (straggler mitigation)
#[derive(Debug, Clone)]
pub struct Checkpoint {
    /// DFS stack frames
    pub stack: Vec<StackFrame>,
    /// Partial Fraction-Score accumulated from embeddings found before timeout
    pub partial_score: f64,
}

impl Checkpoint {
    /// Create a new empty checkpoint
    pub fn new() -> Self {
        Checkpoint {
            stack: Vec::new(),
            partial_score: 0.0,
        }
    }

    /// Check if this checkpoint can be split (has remaining candidates)
    pub fn can_split(&self) -> bool {
        // We can split if any frame in the stack has multiple candidates
        self.stack.iter().any(|frame| frame.candidates.len() > 1)
    }

    /// Split checkpoint into multiple sub-checkpoints for recomposition
    /// Splits the first frame that has multiple candidates
    pub fn split(self) -> Vec<Checkpoint> {
        if self.stack.is_empty() {
            return vec![self];
        }

        // Find frame with multiple candidates
        let split_idx = self.stack.iter().position(|f| f.candidates.len() > 1);
        
        if let Some(idx) = split_idx {
            let mut stack = self.stack;
            let frame = stack.remove(idx);
            let base_stack: Vec<StackFrame> = stack[0..idx].to_vec();
            
            // Clone candidates before consuming
            let candidates = frame.candidates.clone();
            
            candidates.into_iter().map(|candidate| {
                let mut new_stack = base_stack.clone();
                let mut new_frame = frame.clone();
                new_frame.candidates = smallvec![candidate];
                new_stack.push(new_frame);
                
                Checkpoint {
                    stack: new_stack,
                    partial_score: 0.0,
                }
            }).collect()
        } else {
            // Can't split, return as is
            vec![Checkpoint { stack: self.stack, partial_score: self.partial_score }]
        }
    }
}

impl Default for Checkpoint {
    fn default() -> Self {
        Self::new()
    }
}

/// Result of a MATCH task execution
#[derive(Debug)]
pub enum MatchResult {
    /// Match completed successfully
    Complete {
        /// Fractional contribution to support (Δ(v_i, P))
        fractional_contribution: f64,
        /// Found embeddings (pattern_vertex -> data_vertex)
        embeddings: Vec<Vec<usize>>,
    },
    /// Match timed out (straggler), needs recomposition
    Timeout {
        /// Saved search state for resumption
        checkpoint: Checkpoint,
    },
    /// No match found starting from this root vertex
    NotFound,
}

/// Atomic task in T-FSM pipeline
#[derive(Debug)]
pub enum Task {
    /// MATCH(v_i, P): Check isomorphism starting from data vertex v_i
    Match {
        /// Pattern capsule containing pattern state
        pattern: Arc<PatternCapsule>,
        /// Root data vertex to start matching from
        root_vertex: usize,
        /// Optional checkpoint for resumed/recomposed tasks
        checkpoint: Option<Checkpoint>,
        /// Timeout duration for this task
        timeout: Duration,
    },
    
    /// EVALUATE(P): Compute final Fraction-Score and decide frequency
    Evaluate {
        /// Pattern to evaluate
        pattern: Arc<PatternCapsule>,
        /// Threshold τ for frequency decision
        threshold: f64,
    },
    
    /// EXTEND(P): Generate child patterns via rightmost-path extension
    Extend {
        /// Parent pattern to extend
        pattern: Arc<PatternCapsule>,
        /// Projected embeddings for extension generation
        dfs_code: DFSCode,
    },
}

impl Task {
    /// Create a new MATCH task
    pub fn new_match(
        pattern: Arc<PatternCapsule>,
        root_vertex: usize,
        timeout: Duration,
    ) -> Self {
        Task::Match {
            pattern,
            root_vertex,
            checkpoint: None,
            timeout,
        }
    }

    /// Create a MATCH task with checkpoint (for recomposition)
    pub fn new_match_with_checkpoint(
        pattern: Arc<PatternCapsule>,
        root_vertex: usize,
        checkpoint: Checkpoint,
        timeout: Duration,
    ) -> Self {
        Task::Match {
            pattern,
            root_vertex,
            checkpoint: Some(checkpoint),
            timeout,
        }
    }

    /// Create a new EVALUATE task
    pub fn new_evaluate(pattern: Arc<PatternCapsule>, threshold: f64) -> Self {
        Task::Evaluate { pattern, threshold }
    }

    /// Create a new EXTEND task
    pub fn new_extend(pattern: Arc<PatternCapsule>, dfs_code: DFSCode) -> Self {
        Task::Extend { pattern, dfs_code }
    }

    /// Get priority for task scheduling (lower = higher priority)
    /// EVALUATE and EXTEND have higher priority than MATCH
    pub fn priority(&self) -> u8 {
        match self {
            Task::Evaluate { .. } => 0,  // Highest priority
            Task::Extend { .. } => 1,
            Task::Match { .. } => 2,     // Lowest priority
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_checkpoint_new() {
        let checkpoint = Checkpoint::new();
        assert!(checkpoint.stack.is_empty());
        assert_eq!(checkpoint.partial_score, 0.0);
    }

    #[test]
    fn test_checkpoint_split() {
        let mut mapping = FastMapping::new();
        mapping.push(0);
        
        let frame = StackFrame {
            edge_index: 0,
            mapping,
            candidates: smallvec![10, 20, 30],
        };
        
        let checkpoint = Checkpoint {
            stack: vec![frame],
            partial_score: 0.5,
        };

        let splits = checkpoint.split();
        assert_eq!(splits.len(), 3);
        // Each split should have a frame with 1 candidate
        assert_eq!(splits[0].stack[0].candidates.len(), 1);
        assert_eq!(splits[0].stack[0].candidates[0], 10);
    }

    #[test]
    fn test_task_priority() {
        let capsule = Arc::new(PatternCapsule::new(0, DFSCode::new(), 10));
        
        let match_task = Task::new_match(capsule.clone(), 0, Duration::from_millis(100));
        let eval_task = Task::new_evaluate(capsule.clone(), 0.5);
        let extend_task = Task::new_extend(capsule, DFSCode::new());

        assert!(eval_task.priority() < match_task.priority());
        assert!(extend_task.priority() < match_task.priority());
    }
}
