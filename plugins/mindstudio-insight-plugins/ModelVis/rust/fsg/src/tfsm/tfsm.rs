/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 * T-FSM: Task-Based System for Massively Parallel Frequent Subgraph Mining
 *
 * Clean implementation following paper specification:
 * - Domain Table D(label) for candidate vertices
 * - MATCH/EVALUATE/EXTEND task pipeline
 * - Work-stealing scheduler
 * - Fraction-Score anti-monotonic support metric
 *
 * Reference: T-FSM paper (PAR.NSF.GOV/10472679)
 */

/// DEBUG FLAG: Set to true to enable detailed tracing
const DEBUG_TFSM: bool = false;
/// PROFILE FLAG: Set to true to print timing statistics
const PROFILE_TFSM: bool = false;

use std::sync::{Arc, Mutex};
use std::sync::atomic::{AtomicUsize, AtomicBool, AtomicU64, Ordering};
use std::collections::HashMap;
use std::thread;
use std::time::{Duration, Instant};
use dashmap::DashMap;

static TOTAL_MATCH_TIME: AtomicU64 = AtomicU64::new(0);
static TOTAL_CANONICAL_TIME: AtomicU64 = AtomicU64::new(0);
static TOTAL_EXTEND_TIME: AtomicU64 = AtomicU64::new(0);

use crate::gspan::models::{graph::Graph, dfs_code::DFSCode, vertex::Vertex};
use smartstring::alias::String as SmartString;
use super::result::TFSMResult;
use super::work_stealing::WorkStealingPool;
use super::pattern_capsule::{PatternCapsule, PatternStatus};
use super::task::{Task, MatchResult};
use super::matcher::match_pattern;
use super::canonical::CanonicalChecker;

/// Domain Table: maps vertex label to list of vertex IDs with that label
pub type DomainTable = HashMap<usize, Vec<usize>>;

/// Stores embeddings found for a pattern (used for extension)
#[derive(Debug, Clone, Default)]
pub struct PatternEmbeddings {
    /// Pattern DFS code (serialized for hashing)
    pub pattern_key: String,
    /// All embeddings found: each is Vec<pattern_vertex -> data_vertex>
    pub embeddings: Vec<Vec<usize>>,
}

/// T-FSM Algorithm
pub struct TFSM {
    /// Input graph
    graph: Arc<Graph>,
    /// Domain table D(label) -> [vertex_ids]
    domain_table: Arc<DomainTable>,
    /// Minimum support threshold (Fraction-Score)
    min_support: f64,
    /// Minimum pattern size (vertices)
    min_vertices: usize,
    /// Maximum pattern size (vertices)
    max_vertices: usize,
    /// Is Directed Acyclic Graph optimization enabled
    is_dag: bool,
    /// Number of worker threads
    num_threads: usize,
    /// Timeout for straggler detection
    straggler_timeout: Duration,
}

impl TFSM {
    /// Create new T-FSM instance
    pub fn new(
        graph: Graph,
        min_support: f64,
        min_vertices: usize,
        max_vertices: usize,
        is_dag: bool,
        num_threads: usize,
        straggler_timeout_ms: u64,
    ) -> Self {
        // Build domain table: for each label, list all vertices with that label
        let mut domain_table: DomainTable = HashMap::new();
        for (v_id, vertex) in graph.vertices.iter().enumerate() {
            domain_table.entry(vertex.label)
                .or_default()
                .push(v_id);
        }

        TFSM {
            graph: Arc::new(graph),
            domain_table: Arc::new(domain_table),
            min_support,
            min_vertices,
            max_vertices,
            is_dag,
            num_threads: num_threads.max(1),
            straggler_timeout: Duration::from_millis(straggler_timeout_ms),
        }
    }

    /// Run T-FSM mining algorithm
    pub fn run(&mut self) -> TFSMResult {
        let start = Instant::now();
        if DEBUG_TFSM { println!("[TFSM] Starting T-FSM mining process..."); }
        let result = Arc::new(Mutex::new(TFSMResult::new()));
        let pool = Arc::new(WorkStealingPool::new(self.num_threads));
        
        // Storage for embeddings (needed for EXTEND) - DashMap for lock-free concurrent access
        let embeddings_store: Arc<DashMap<usize, PatternEmbeddings>> = 
            Arc::new(DashMap::new());
        
        // Pattern ID counter
        let pattern_counter = Arc::new(AtomicUsize::new(0));
        
        // Generate and inject initial 1-edge patterns
        let initial_patterns = self.generate_initial_patterns(&pattern_counter);
        
        if DEBUG_TFSM {
            println!("[TFSM] Generated {} initial 1-edge patterns", initial_patterns.len());
            for (capsule, domain) in &initial_patterns {
                println!("  Pattern {:3}: {} edges, domain size={}", 
                    capsule.pattern_id, capsule.dfs_code.dfs_vec.len(), domain.len());
            }
        }
        
        if initial_patterns.is_empty() {
            if DEBUG_TFSM { println!("[TFSM] No initial patterns, exiting"); }
            return TFSMResult::new();
        }
        
        // Inject initial MATCH tasks
        let mut total_match_tasks = 0;
        for (capsule, domain) in initial_patterns {
            let capsule = Arc::new(capsule);
            for root_v in domain {
                pool.inject(Task::new_match(
                    capsule.clone(),
                    root_v,
                    self.straggler_timeout,
                ));
                total_match_tasks += 1;
            }
        }
        if DEBUG_TFSM { println!("[TFSM] Injected {} initial MATCH tasks", total_match_tasks); }
        
        // Worker threads
        let run_start = Instant::now();
        let setup_time = run_start.duration_since(start);
        
        let done = Arc::new(AtomicBool::new(false));
        let active_workers = Arc::new(AtomicUsize::new(self.num_threads));
        let mut handles = Vec::new();
        
        let workers = pool.create_workers();
        for (i, queue) in workers.into_iter().enumerate() {
            let pool_ref = pool.clone();
            let graph_ref = self.graph.clone();
            let result_ref = result.clone();
            let embeddings_ref = embeddings_store.clone();
            let done_ref = done.clone();
            let active_ref = active_workers.clone();
            let pattern_counter_ref = pattern_counter.clone();
            let min_sup = self.min_support;
            let max_v = self.max_vertices;
            let is_dag = self.is_dag;
            let timeout = self.straggler_timeout;
            let domain_table = self.domain_table.clone();
            
            handles.push(thread::spawn(move || {
                worker_loop(
                    i,
                    queue, pool_ref, graph_ref, result_ref, embeddings_ref,
                    done_ref, active_ref, pattern_counter_ref,
                    min_sup, max_v, is_dag, timeout, domain_table,
                );
            }));
        }
        
        // Wait for completion
        for handle in handles {
            handle.join().unwrap();
        }
        
        if PROFILE_TFSM {
            println!("[PROFILE] Setup time: {:.2}ms", setup_time.as_secs_f64() * 1000.0);
            println!("[PROFILE] Worker execution time: {:.2}ms", run_start.elapsed().as_secs_f64() * 1000.0);
            println!("[PROFILE] Total T-FSM run time: {:.2}ms", start.elapsed().as_secs_f64() * 1000.0);
            println!("[PROFILE] Breakdown:");
            println!("[PROFILE]   Match Time:     {:.2}ms", TOTAL_MATCH_TIME.load(Ordering::Relaxed) as f64 / 1000.0);
            println!("[PROFILE]   Canonical Time: {:.2}ms", TOTAL_CANONICAL_TIME.load(Ordering::Relaxed) as f64 / 1000.0);
            println!("[PROFILE]   Extend Time:    {:.2}ms", TOTAL_EXTEND_TIME.load(Ordering::Relaxed) as f64 / 1000.0);
        }
        
        let final_result = result.lock().unwrap();
        final_result.clone()
    }
    
    /// Generate initial 1-edge frequent pattern candidates
    fn generate_initial_patterns(
        &self,
        counter: &AtomicUsize,
    ) -> Vec<(PatternCapsule, Vec<usize>)> {
        // Count edge types: (from_label, e_label, to_label) -> source vertices
        let mut edge_patterns: HashMap<(usize, SmartString, usize), Vec<usize>> = HashMap::new();
        
        for (v_id, vertex) in self.graph.vertices.iter().enumerate() {
            for edge in &vertex.edges {
                let to_vertex = &self.graph.vertices[edge.to];
                let key = (vertex.label, edge.e_label.clone(), to_vertex.label);
                edge_patterns.entry(key)
                    .or_default()
                    .push(v_id);
            }
        }
        
        let mut patterns = Vec::new();
        
        for ((from_label, e_label, to_label), domain) in edge_patterns {
            // Check minimum support (domain size as initial estimate)
            if (domain.len() as f64) < self.min_support {
                continue;
            }
            
            // Create DFS code for 1-edge pattern
            let mut dfs_code = DFSCode::new();
            dfs_code.push(0, 1, from_label, e_label, to_label);
            
            let pattern_id = counter.fetch_add(1, Ordering::SeqCst);
            let domain_len = domain.len();
            
            let capsule = PatternCapsule::new(pattern_id, dfs_code, domain_len);
            patterns.push((capsule, domain));
        }
        
        patterns
    }
}

/// Worker thread main loop
fn worker_loop(
    worker_id: usize,
    queue: super::work_stealing::TaskQueue,
    pool: Arc<WorkStealingPool>,
    graph: Arc<Graph>,
    result: Arc<Mutex<TFSMResult>>,
    embeddings_store: Arc<DashMap<usize, PatternEmbeddings>>,
    done: Arc<AtomicBool>,
    active_workers: Arc<AtomicUsize>,
    pattern_counter: Arc<AtomicUsize>,
    min_support: f64,
    max_vertices: usize,
    is_dag: bool,
    timeout: Duration,
    domain_table: Arc<DomainTable>,
) {
    let mut total_active = Duration::new(0, 0);
    let mut total_idle = Duration::new(0, 0);
    let mut tasks_processed = 0;

    loop {
        // Try to get task
        if let Some(task) = queue.next_task() {
            let start = Instant::now();
            process_task(
                task, &queue, &pool, &graph, &result, &embeddings_store,
                &pattern_counter, min_support, max_vertices, is_dag, timeout, &domain_table,
            );
            total_active += start.elapsed();
            tasks_processed += 1;
        } else {
            // No local task, try to steal or check termination
            let idle_start = Instant::now();
            let prev_active = active_workers.fetch_sub(1, Ordering::SeqCst);
            
            // OPTIMIZATION: If we are the last active worker and pool is empty, terminate immediately
            if prev_active == 1 && pool.is_empty() && queue.is_empty() {
                done.store(true, Ordering::SeqCst);
            }
            
            let mut idle_count = 0;
            // Reduced idle wait for faster response to new tasks
            while idle_count < 20 {
                // Check if global termination happened (by another worker)
                if done.load(Ordering::SeqCst) {
                    break;
                }
                
                thread::sleep(Duration::from_micros(100)); // 0.1ms instead of 1ms
                
                if !queue.is_empty() || !pool.is_empty() {
                    break;
                }
                idle_count += 1;
            }
            
            // Re-activate specific logic
            // If we broke due to work -> active++
            // If we broke due to done -> active++ then break match loop
            // If we ran out of time -> check global term (redundant but safe) -> active++
            
            // Check global termination again (if timeout reached)
             if idle_count >= 50 {
                if active_workers.load(Ordering::SeqCst) == 0 && pool.is_empty() {
                    done.store(true, Ordering::SeqCst);
                }
            }
            
            active_workers.fetch_add(1, Ordering::SeqCst);
            total_idle += idle_start.elapsed();
        }
        
        if done.load(Ordering::SeqCst) {
            break;
        }
    }
    
    if PROFILE_TFSM {
        println!("[PROFILE] Worker {}: Active={:.2}ms ({} tasks), Idle={:.2}ms", 
            worker_id, total_active.as_secs_f64()*1000.0, tasks_processed, total_idle.as_secs_f64()*1000.0);
    }
}

/// Process a single task
fn process_task(
    task: Task,
    _queue: &super::work_stealing::TaskQueue,
    pool: &WorkStealingPool,
    graph: &Graph,
    result: &Arc<Mutex<TFSMResult>>,
    embeddings_store: &Arc<DashMap<usize, PatternEmbeddings>>,
    pattern_counter: &AtomicUsize,
    min_support: f64,
    max_vertices: usize,
    is_dag: bool,
    timeout: Duration,
    domain_table: &Arc<DomainTable>,
) {
    match task {
        Task::Match { pattern, root_vertex, checkpoint, timeout: task_timeout } => {
            // Skip if pattern already pruned
            if pattern.get_status() == PatternStatus::Pruned {
                return;
            }
            
            if DEBUG_TFSM && pattern.dfs_code.dfs_vec.len() > 1 {
                println!("[MATCH] Pattern {:3} ({}v {}e), root_v={}", 
                    pattern.pattern_id, 
                    pattern.vertex_count(),
                    pattern.dfs_code.dfs_vec.len(),
                    root_vertex);
                println!("  DFS code:");
                for (i, dfs) in pattern.dfs_code.dfs_vec.iter().enumerate() {
                    println!("    [{}] {}->{} labels:({},{},{})", 
                        i, dfs.from, dfs.to, dfs.from_label, dfs.e_label, dfs.to_label);
                }
            }
            
            // Execute subgraph isomorphism
            let m_start = Instant::now();
            let match_result = match_pattern(
                &pattern.dfs_code,
                graph,
                root_vertex,
                checkpoint,
                task_timeout,
            );
            TOTAL_MATCH_TIME.fetch_add(m_start.elapsed().as_micros() as u64, Ordering::Relaxed);
            
            if DEBUG_TFSM && pattern.dfs_code.dfs_vec.len() > 1 {
                match &match_result {
                    MatchResult::Complete { embeddings, .. } => 
                        println!("[MATCH] Pattern {:3} root={}: FOUND {} embeddings", 
                            pattern.pattern_id, root_vertex, embeddings.len()),
                    MatchResult::NotFound => 
                        println!("[MATCH] Pattern {:3} root={}: NOT FOUND", 
                            pattern.pattern_id, root_vertex),
                    MatchResult::Timeout { .. } => 
                        println!("[MATCH] Pattern {:3} root={}: TIMEOUT", 
                            pattern.pattern_id, root_vertex),
                }
            }
            
            match match_result {
                MatchResult::Complete { fractional_contribution: _, embeddings } => {
                    // FS is computed globally in EVALUATE, not incrementally
                    // pattern.add_fraction_score(fractional_contribution);
                    
                    // Store embeddings for later EXTEND - lock-free per-entry access
                    if !embeddings.is_empty() {
                        embeddings_store
                            .entry(pattern.pattern_id)
                            .or_default()
                            .embeddings.extend(embeddings);
                    }
                    
                    // Check if all MATCH tasks for this pattern are complete
                    if pattern.complete_task() {
                        pool.inject(Task::new_evaluate(pattern.clone(), min_support));
                    }
                },
                MatchResult::Timeout { checkpoint: cp } => {
                    // Straggler mitigation: split and reschedule
                    let sub_checkpoints = cp.split();
                    for sub_cp in sub_checkpoints {
                        pool.inject(Task::new_match_with_checkpoint(
                            pattern.clone(),
                            root_vertex,
                            sub_cp,
                            timeout,
                        ));
                    }
                },
                MatchResult::NotFound => {
                    // No match from this root
                    if pattern.complete_task() {
                        pool.inject(Task::new_evaluate(pattern.clone(), min_support));
                    }
                }
            }
        },
        
        Task::Evaluate { pattern, threshold } => {
            // Get stored embeddings for Global Fraction-Score computation
            let embeddings = embeddings_store
                .get(&pattern.pattern_id)
                .map(|e| e.embeddings.clone())
                .unwrap_or_default();

            // Compute FS globally (paper compliance §6.3)
            let counts = super::fraction_score::build_vertex_counts(&embeddings);
            let fs = super::fraction_score::compute_fractional_contribution(&embeddings, &counts);
            
            if DEBUG_TFSM {
                println!("[EVALUATE] Pattern {:3}: FS={:.2}, threshold={:.2}, vertices={}, embeddings={}",
                    pattern.pattern_id, fs, threshold, pattern.vertex_count(), embeddings.len());
            }
            
            if fs >= threshold {
                // Pattern is frequent
                pattern.set_status(PatternStatus::Frequent);
                
                // Add to result
                {
                    let mut res = result.lock().unwrap();
                    res.add_pattern(pattern.dfs_code.clone(), fs, embeddings.clone());
                    if DEBUG_TFSM {
                        println!("[EVALUATE] Pattern {:3} is FREQUENT, added to result (total: {})",
                            pattern.pattern_id, res.pattern_count());
                    }
                }
                
                // Generate extensions if not at max size
                if pattern.vertex_count() < max_vertices {
                    // Embeddings already fetched
                    
                    if DEBUG_TFSM {
                        println!("[EXTEND] Pattern {:3}: found {} embeddings for extension",
                            pattern.pattern_id, embeddings.len());
                    }
                    
                    // Generate extensions from embeddings
                    let e_start = Instant::now();
                    let extensions = generate_extensions(
                        &pattern.dfs_code,
                        graph,
                        &embeddings,
                        domain_table,
                        is_dag,
                        pattern_counter,
                    );
                    TOTAL_EXTEND_TIME.fetch_add(e_start.elapsed().as_micros() as u64, Ordering::Relaxed);
                    
                    if DEBUG_TFSM {
                        println!("[EXTEND] Pattern {:3}: generated {} child patterns",
                            pattern.pattern_id, extensions.len());
                    }
                    
                    // Inject MATCH tasks for each extended pattern
                    let mut injected = 0;
                    for (child_capsule, child_domain) in extensions {
                        let child = Arc::new(child_capsule);
                        for root_v in child_domain {
                            pool.inject(Task::new_match(child.clone(), root_v, timeout));
                            injected += 1;
                        }
                    }
                    if DEBUG_TFSM && injected > 0 {
                        println!("[EXTEND] Pattern {:3}: injected {} new MATCH tasks",
                            pattern.pattern_id, injected);
                    }
                } else if DEBUG_TFSM {
                    println!("[EXTEND] Pattern {:3}: at max_vertices ({}), no extension",
                        pattern.pattern_id, max_vertices);
                }
            } else {
                // Pattern is infrequent, prune
                pattern.set_status(PatternStatus::Pruned);
                if DEBUG_TFSM {
                    println!("[EVALUATE] Pattern {:3}: PRUNED (FS {:.2} < threshold {:.2})",
                        pattern.pattern_id, fs, threshold);
                }
            }
        },
        
        Task::Extend { .. } => {
            // Extension is handled inline in EVALUATE for correctness
        }
    }
}

/// Generate rightmost-path extensions from embeddings
fn generate_extensions(
    parent_code: &DFSCode,
    graph: &Graph,
    embeddings: &[Vec<usize>],
    _domain_table: &Arc<DomainTable>,
    is_dag: bool,
    counter: &AtomicUsize,
) -> Vec<(PatternCapsule, Vec<usize>)> {
    if embeddings.is_empty() {
        if DEBUG_TFSM { println!("  [EXT] No embeddings, cannot extend"); }
        return Vec::new();
    }
    
    let rm_path = parent_code.build_rm_path();
    if rm_path.is_empty() {
        if DEBUG_TFSM { println!("  [EXT] Empty rm_path, cannot extend"); }
        return Vec::new();
    }
    
    let num_pattern_vertices = parent_code.count_node();
    let rightmost_pattern_vertex = parent_code.dfs_vec[rm_path[0]].to;
    
    if DEBUG_TFSM {
        println!("  [EXT] rm_path={:?}, num_vertices={}, rm_vertex={}",
            rm_path, num_pattern_vertices, rightmost_pattern_vertex);
        println!("  [EXT] Parent DFS code:");
        for (i, dfs) in parent_code.dfs_vec.iter().enumerate() {
            println!("    edge {}: {}->{} (labels: {}->{}->{})", 
                i, dfs.from, dfs.to, dfs.from_label, dfs.e_label, dfs.to_label);
        }
    }
    
    // Collect extensions: (from, to, from_label, e_label, to_label) -> (source rm vertex, root vertex)
    // NOTE: The domain for MATCH tasks must be the vertices matching pattern vertex 0 (the root),
    // not the rightmost vertex! The matcher starts from root_vertex and checks first_dfs.from_label.
    let mut forward_exts: rustc_hash::FxHashMap<(usize, usize, SmartString, usize), rustc_hash::FxHashSet<usize>> = 
        rustc_hash::FxHashMap::default();
    let mut backward_exts: rustc_hash::FxHashMap<(usize, usize, SmartString), rustc_hash::FxHashSet<usize>> = 
        rustc_hash::FxHashMap::default();
    
    for (emb_idx, embedding) in embeddings.iter().enumerate() {
        if embedding.len() < num_pattern_vertices {
            if DEBUG_TFSM {
                println!("  [EXT] Skipping embedding {}: len {} < {}", 
                    emb_idx, embedding.len(), num_pattern_vertices);
            }
            continue;
        }
        
        // Get data vertex corresponding to rightmost pattern vertex
        let rm_data_vertex = embedding[rightmost_pattern_vertex];
        // CRITICAL: Domain root is embedding[0] - the vertex matching pattern vertex 0
        let root_data_vertex = embedding[0];
        
        if DEBUG_TFSM && emb_idx < 3 {
            println!("  [EXT] Embedding {}: {:?}, rm_data_v={}, root_v={}", 
                emb_idx, embedding, rm_data_vertex, root_data_vertex);
            println!("    Edges from rm_data_v: {:?}", 
                graph.vertices[rm_data_vertex].edges.iter()
                    .map(|e| format!("->{} ({})", e.to, e.e_label)).collect::<Vec<_>>());
        }
        
        // Forward extensions: from rightmost vertex to NEW vertex
        for edge in &graph.vertices[rm_data_vertex].edges {
            let to_data = edge.to;
            
            // Skip if target already in embedding (would be backward edge)
            if embedding.contains(&to_data) {
                continue;
            }
            
            let to_label = graph.vertices[to_data].label;
            let key = (rightmost_pattern_vertex, num_pattern_vertices, edge.e_label.clone(), to_label);
            
            if DEBUG_TFSM && emb_idx < 3 {
                println!("    Forward ext: pattern v{}->{}, e_label={}, to_label={}, root_v={}",
                    rightmost_pattern_vertex, num_pattern_vertices, edge.e_label, to_label, root_data_vertex);
            }
            
            // Use root_data_vertex (embedding[0]) as domain - this is the correct match starting point!
            forward_exts.entry(key)
                .or_default()
                .insert(root_data_vertex);
        }
        
        // Backward extensions: from rightmost vertex to vertex ON rightmost path
        // (Skip for DAGs as they don't have cycles)
        if !graph.directed || !is_dag {
            for &rm_idx in &rm_path[1..] {
                let target_pattern_v = parent_code.dfs_vec[rm_idx].from;
                let target_data_v = embedding[target_pattern_v];
                
                // Check if edge exists to target
                for edge in &graph.vertices[rm_data_vertex].edges {
                    if edge.to == target_data_v {
                        let key = (rightmost_pattern_vertex, target_pattern_v, edge.e_label.clone());
                        backward_exts.entry(key)
                            .or_default()
                            .insert(root_data_vertex);
                    }
                }
            }
        }
    }
    
    if DEBUG_TFSM {
        println!("  [EXT] Found {} forward ext types, {} backward ext types",
            forward_exts.len(), backward_exts.len());
    }
    
    let mut result = Vec::new();
    
    // Create forward extension patterns
    for ((from_p, to_p, e_label, to_label), sources) in forward_exts {
        let mut new_code = parent_code.clone();
        new_code.push(from_p, to_p, Vertex::NIL_V_LABEL, e_label, to_label);
        
        // Strict canonical check (Paper §2.1)
        // Match gSpan config: directed=true, avoid_overlap=true, is_dag=true (for this graph)
        let c_start = Instant::now();
        let checker = CanonicalChecker::new(graph.directed, true, is_dag);
        let is_min = checker.is_min(&mut new_code);
        TOTAL_CANONICAL_TIME.fetch_add(c_start.elapsed().as_micros() as u64, Ordering::Relaxed);
        
        if !is_min {
            continue;
        }
        
        // Get domain for new pattern (unique sources)
        let domain: Vec<usize> = sources.into_iter().collect();
        
        let pattern_id = counter.fetch_add(1, Ordering::SeqCst);
        let capsule = PatternCapsule::new(pattern_id, new_code, domain.len());
        result.push((capsule, domain));
    }
    
    // Create backward extension patterns
    for ((from_p, to_p, e_label), sources) in backward_exts {
        let mut new_code = parent_code.clone();
        let from_label = Vertex::NIL_V_LABEL; // Backward edge doesn't add new vertex
        new_code.push(from_p, to_p, from_label, e_label, Vertex::NIL_V_LABEL);
        
        if new_code.dfs_vec.is_empty() { continue; }
        
        // Strict canonical check (Paper §2.1)
        // Match gSpan config: directed=true, avoid_overlap=true, is_dag=true (for this graph)
        let c_start = Instant::now();
        let checker = CanonicalChecker::new(graph.directed, true, is_dag);
        let is_min = checker.is_min(&mut new_code);
        TOTAL_CANONICAL_TIME.fetch_add(c_start.elapsed().as_micros() as u64, Ordering::Relaxed);
        
        if !is_min {
            continue;
        }
        
        let domain: Vec<usize> = sources.into_iter().collect();
        
        let pattern_id = counter.fetch_add(1, Ordering::SeqCst);
        let capsule = PatternCapsule::new(pattern_id, new_code, domain.len());
        result.push((capsule, domain));
    }
    
    result
}


