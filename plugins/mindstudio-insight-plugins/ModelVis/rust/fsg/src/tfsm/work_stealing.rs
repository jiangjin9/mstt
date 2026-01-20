/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 * Work-Stealing Deque for T-FSM Task Scheduling
 * 
 * Implementation follows Chase-Lev deque semantics:
 * - Owner thread: LIFO push/pop at head (locality-friendly)
 * - Stealer threads: FIFO steal from tail (load balancing)
 */

use std::sync::Arc;
use crossbeam_deque::{Injector, Stealer, Worker};

use super::task::Task;

/// Work-stealing task queue for a single comper thread
/// 
/// Uses crossbeam-deque for lock-free work-stealing operations
pub struct TaskQueue {
    /// Local work queue (owned by this thread)
    local: Worker<Task>,
    /// Global injector for initial task distribution
    injector: Arc<Injector<Task>>,
    /// Stealers from other threads' queues
    stealers: Vec<Stealer<Task>>,
}

impl TaskQueue {
    pub fn new(injector: Arc<Injector<Task>>) -> Self {
        TaskQueue {
            local: Worker::new_lifo(),
            injector,
            stealers: Vec::new(),
        }
    }

    pub fn stealer(&self) -> Stealer<Task> {
        self.local.stealer()
    }

    pub fn add_stealers(&mut self, stealers: Vec<Stealer<Task>>) {
        self.stealers = stealers;
    }

    /// LIFO push (head)
    pub fn push(&self, task: Task) {
        self.local.push(task);
    }

    /// LIFO pop (head)
    pub fn pop(&self) -> Option<Task> {
        self.local.pop()
    }

    /// FIFO steal (tail) - tries other workers, then global injector
    fn steal_from_others(&self) -> Option<Task> {
        // Try stealing from other workers first
        for stealer in &self.stealers {
            if let crossbeam_deque::Steal::Success(task) = stealer.steal() {
                return Some(task);
            }
        }
        
        // If no tasks from other workers, try global injector
        loop {
            match self.injector.steal() {
                crossbeam_deque::Steal::Success(task) => return Some(task),
                crossbeam_deque::Steal::Empty => return None,
                crossbeam_deque::Steal::Retry => continue,
            }
        }
    }

    /// Get next task: try local first, then steal
    pub fn next_task(&self) -> Option<Task> {
        // 1. Try local queue (LIFO - cache friendly)
        if let Some(task) = self.pop() {
            return Some(task);
        }

        // 2. Local queue empty, try stealing (FIFO from others)
        self.steal_from_others()
    }

    pub fn is_empty(&self) -> bool {
        self.local.is_empty()
    }
}

/// Thread pool manager for work-stealing scheduler
pub struct WorkStealingPool {
    /// Global task injector for initial distribution
    pub injector: Arc<Injector<Task>>,
    /// Number of worker threads
    num_workers: usize,
}

impl WorkStealingPool {
    pub fn new(num_workers: usize) -> Self {
        WorkStealingPool {
            injector: Arc::new(Injector::new()),
            num_workers,
        }
    }

    pub fn inject(&self, task: Task) {
        self.injector.push(task);
    }

    pub fn inject_batch(&self, tasks: impl IntoIterator<Item = Task>) {
        for task in tasks {
            self.injector.push(task);
        }
    }

    pub fn create_workers(&self) -> Vec<TaskQueue> {
        let mut workers: Vec<TaskQueue> = (0..self.num_workers)
            .map(|_| TaskQueue::new(self.injector.clone()))
            .collect();

        // Exchange stealers between workers
        let all_stealers: Vec<Stealer<Task>> = workers.iter().map(|w| w.stealer()).collect();
        
        for (i, worker) in workers.iter_mut().enumerate() {
            let others: Vec<Stealer<Task>> = all_stealers
                .iter()
                .enumerate()
                .filter(|(j, _)| *j != i)
                .map(|(_, s): (usize, &Stealer<Task>)| s.clone())
                .collect();
            worker.add_stealers(others);
        }

        workers
    }

    pub fn is_empty(&self) -> bool {
        self.injector.is_empty()
    }

    pub fn num_workers(&self) -> usize {
        self.num_workers
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Arc;
    use std::time::Duration;
    use crate::gspan::models::dfs_code::DFSCode;
    use crate::tfsm::pattern_capsule::PatternCapsule;

    #[test]
    fn test_task_queue_lifo() {
        let injector = Arc::new(Injector::new());
        let queue = TaskQueue::new(injector);
        
        let capsule = Arc::new(PatternCapsule::new(0, DFSCode::new(), 10));
        
        queue.push(Task::new_match(capsule.clone(), 0, Duration::from_millis(100)));
        queue.push(Task::new_match(capsule.clone(), 1, Duration::from_millis(100)));
        queue.push(Task::new_match(capsule, 2, Duration::from_millis(100)));

        // LIFO: should get task with root_vertex=2 first
        if let Some(Task::Match { root_vertex, .. }) = queue.pop() {
            assert_eq!(root_vertex, 2);
        } else {
            panic!("Expected Match task");
        }
    }

    #[test]
    fn test_work_stealing_pool() {
        let pool = WorkStealingPool::new(4);
        
        let capsule = Arc::new(PatternCapsule::new(0, DFSCode::new(), 10));
        pool.inject(Task::new_match(capsule, 0, Duration::from_millis(100)));
        
        assert!(!pool.is_empty());
        
        let workers = pool.create_workers();
        assert_eq!(workers.len(), 4);
    }
}
