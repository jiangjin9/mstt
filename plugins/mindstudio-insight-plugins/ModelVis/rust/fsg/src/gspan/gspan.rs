/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::BTreeMap;

use rustc_hash::FxHashSet;
use smartstring::alias::String;

use crate::gspan::{
    misc::{
        get_backward, get_forward_edges, get_forward_pure, get_forward_rm_path, is_inner_support_greater,
    },
    models::{
        dfs_code::DFSCode, edge::Edge, graph::Graph, history::History, projected::Projected,
        vertex::Vertex,
    },
    result::MaxDFSCodeGraphResult,
};

pub struct GSpan {
    trans: Vec<Graph>,    // 图列表
    min_sup: usize,       // Min support, 相同结果在不同图中出现的最小次数
    inner_min_sup: usize, // 相同结构在同一图中出现的最小次数
    max_pat_min: usize,   // Minimum number of patterns(vertices) to be output
    max_pat_max: usize,   // Maximum number of patterns(vertices) to be output
    directed: bool,       // 是否有向图
    avoid_overlap: bool,  // 是否要防止找到的重复结构存在覆盖，默认为 true
}

fn start_edge_num(map: &BTreeMap<usize, BTreeMap<String, BTreeMap<usize, Projected>>>) -> usize {
    fn helper_2(map: &BTreeMap<usize, Projected>) -> usize {
        map.values().len()
    }

    fn helper(map: &BTreeMap<String, BTreeMap<usize, Projected>>) -> usize {
        map.values()
            .map(|inner_map| helper_2(inner_map))
            .reduce(|a, b| a + b)
            .unwrap_or(0)
    }

    map.values()
        .map(|inner_map| helper(inner_map))
        .reduce(|a, b| a + b)
        .unwrap_or(0)
}

fn max_projected_num(map: &BTreeMap<usize, BTreeMap<String, BTreeMap<usize, Projected>>>) -> usize {
    fn helper_2(map: &BTreeMap<usize, Projected>) -> usize {
        map.values()
            .map(|p| p.projections.len())
            .reduce(|a, b| a + b)
            .unwrap_or(0)
    }

    fn helper(map: &BTreeMap<String, BTreeMap<usize, Projected>>) -> usize {
        map.values()
            .map(|inner_map| helper_2(inner_map))
            .reduce(|a, b| a + b)
            .unwrap_or(0)
    }

    map.values()
        .map(|inner_map| helper(inner_map))
        .reduce(|a, b| a + b)
        .unwrap_or(0)
}

impl GSpan {
    pub fn new(
        graphs: Vec<Graph>,
        min_sup: usize,
        inner_min_sup: usize,
        max_pat_min: usize,
        max_pat_max: usize,
        directed: bool,
    ) -> GSpan {
        GSpan {
            trans: graphs,
            min_sup,
            inner_min_sup,
            max_pat_min,
            max_pat_max,
            directed,
            avoid_overlap: true, // 默认为 true
        }
    }

    pub fn run(&self) -> (usize, MaxDFSCodeGraphResult) {
        // 0. Prepare the Result
        let mut result = MaxDFSCodeGraphResult::default();
        result.set_config(
            self.min_sup,
            self.inner_min_sup,
            self.max_pat_min,
            self.max_pat_max,
        );

        // 1. Find single node frequent fsg, if requested
        // FIXME: 待处理 == 1 时，result 应如何加入 single_vertex_frequent_map, single_vertex_label_frequent_map,
        if self.max_pat_min <= 1 {
            let mut single_vertex_graph_map: BTreeMap<
                usize,
                BTreeMap<usize, (FxHashSet<usize>, usize)>,
            > = BTreeMap::new();
            let mut single_vertex_label_frequent_map: BTreeMap<usize, usize> = BTreeMap::new(); // 一个 graph 内重复的 vertex 的频繁度只记录一次
            self.find_frequent_single_vertex(
                &mut single_vertex_graph_map,
                &mut single_vertex_label_frequent_map,
            );
        }

        // 2. Report the single vertex fsgs
        let mut next_gid: usize = 0;

        // 3. Subgraphs > Vertices
        // root: [from_label][e_label][to_label] -> Projected
        let mut root: BTreeMap<usize, BTreeMap<String, BTreeMap<usize, Projected>>> =
            BTreeMap::new();
        for g in &self.trans {
            for from in &g.vertices {
                let edges: Vec<&Edge> = get_forward_edges(&g, from);
                if edges.is_empty() {
                    continue;
                }
                for edge in &edges {
                    let key_1 = from.label;
                    let root_1 = root.entry(key_1).or_default();
                    let key_2 = edge.e_label.clone();
                    let root_2 = root_1.entry(key_2).or_default();
                    let key_3 = g.get_vertex(edge.to).unwrap().label;
                    let root_3 = root_2.entry(key_3).or_insert(Projected::new(self.avoid_overlap));
                    root_3.push(g.id, edge, None);
                }
            }
        }
        println!("initial edges: {}", start_edge_num(&root));
        println!("all projected: {}", max_projected_num(&root));
        let mut times = 0u32;
        let mut dfs_code = DFSCode::new();
        for (&from_label_key, from_label_value) in root.iter() {
            for (e_label_key, e_label_value) in from_label_value.iter() {
                for (&to_label_key, to_label_value) in e_label_value.iter() {
                    // 防止覆盖的情况下，如果初始结构只有一个，则在他基础上扩展来的子图都是覆盖的，因此过滤掉
                    if self.avoid_overlap && to_label_value.projections.len() <= 1 {
                        continue;
                    }
                    dfs_code.push(
                        0,
                        1,
                        from_label_key,
                        e_label_key.clone(),
                        to_label_key,
                    );
                    times += 1;
                    println!("start mining..{}", times);
                    let should_record = self.sub_mining(to_label_value, &mut dfs_code, &mut next_gid, &mut result);
                    dfs_code.pop_with_set_result(to_label_value, &mut result, should_record);
                }
            }
        }
        (next_gid, result)
    }

    fn find_frequent_single_vertex(
        &self,
        single_vertex_graph_map: &mut BTreeMap<usize, BTreeMap<usize, (FxHashSet<usize>, usize)>>,
        single_vertex_label_frequent_map: &mut BTreeMap<usize, usize>,
    ) {
        for graph in &self.trans {
            for vertex in &graph.vertices {
                let key = vertex.label;
                let d = single_vertex_graph_map.entry(graph.id).or_default();
                if d.get(&key).is_none() {
                    single_vertex_label_frequent_map
                        .entry(key)
                        .and_modify(|f| *f += 1)
                        .or_insert(1);
                }
                d.entry(key)
                    .and_modify(|v| {
                        v.0.insert(vertex.name);
                        v.1 += 1;
                    })
                    .or_insert(([vertex.name].iter().copied().collect(), 1));
            }
        }
    }

    /// 挖掘算法，如果是停止挖掘，则说明结果不符合要求，返回 false
    /// 如果函数正常完成，则说明结构符合要求，返回 true
    fn sub_mining(
        &self,
        projected: &Projected,
        dfs_code: &mut DFSCode,
        next_gid: &mut usize,
        result: &mut MaxDFSCodeGraphResult,
    ) -> bool {
        println!("mining ->{}", dfs_code.dfs_vec.len());
        if self.should_stop_mining(projected, dfs_code) {
            println!("mining <-{}", dfs_code.dfs_vec.len());
            return false;
        }
        *next_gid += 1;

        /*
         * We just outputted a frequent sub-graph. As it is frequent enough, so
         * might be its (n+1)-extension-graphs, hence we enumerate them all.
         */
        let min_rm_path = dfs_code.build_rm_path();
        let min_label = dfs_code.get_dfs(0).from_label;
        let max_to_code = dfs_code.get_dfs(min_rm_path[0]).to;

        let (new_fwd_root, new_bck_root) =
            self.generate_next_root(projected, dfs_code, &min_rm_path, min_label, max_to_code);

        // Test all extended substructures..
        // .. backward
        for (to_key, to_value) in new_bck_root.iter() {
            for (e_label_key, e_label_value) in to_value.iter() {
                dfs_code.push(
                    max_to_code,
                    *to_key,
                    Vertex::NIL_V_LABEL,
                    e_label_key.clone(),
                    Vertex::NIL_V_LABEL,
                );
                let should_record = self.sub_mining(e_label_value, dfs_code, next_gid, result);
                dfs_code.pop_with_set_result(e_label_value, result, should_record);
            }
        }
        // .. forward
        for (from_key, from_value) in new_fwd_root.iter().rev() {
            for (e_label_key, e_label_value) in from_value.iter() {
                for (&to_label_key, to_label_value) in e_label_value.iter() {
                    dfs_code.push(
                        *from_key,
                        max_to_code + 1,
                        Vertex::NIL_V_LABEL,
                        e_label_key.clone(),
                        to_label_key,
                    );
                    let should_record = self.sub_mining(to_label_value, dfs_code, next_gid, result);
                    dfs_code.pop_with_set_result(to_label_value, result, should_record);
                }
            }
        }
        true
    }

    pub fn generate_next_root<'a>(
        &'a self,
        projected: &'a Projected<'a>,
        dfs_code: &DFSCode,
        min_rm_path: &Vec<usize>,
        min_label: usize,
        max_to_code: usize,
    ) -> (
        BTreeMap<usize, BTreeMap<String, BTreeMap<usize, Projected<'a>>>>,
        BTreeMap<usize, BTreeMap<String, Projected<'a>>>,
    ) {
        // [from][e_label][to_label] -> Projected
        let mut new_fwd_root: BTreeMap<usize, BTreeMap<String, BTreeMap<usize, Projected>>> =
            BTreeMap::new();
        // [to][e_label] -> Projected
        let mut new_bck_root: BTreeMap<usize, BTreeMap<String, Projected>> = BTreeMap::new();

        // Enumerate all possible one edge extensions of the current substructure.
        for a_projected in projected.projections.iter() {
            let gid = a_projected.gid;
            let history = History::build(&self.trans[gid], a_projected);

            // backward
            for i in (0..min_rm_path.len()).rev() {
                let e = get_backward(
                    &self.trans[gid],
                    history.histories.get(min_rm_path[i]).unwrap(),
                    history.histories.get(min_rm_path[0]).unwrap(),
                    &history,
                );
                if let Some(e) = e {
                    let key_1 = dfs_code.get_dfs(min_rm_path[i]).from;
                    let root_1 = new_bck_root.entry(key_1).or_default();
                    let key_2: &String = &e.e_label;
                    let root_2 = root_1.entry(key_2.clone()).or_insert(Projected::new(self.avoid_overlap));
                    root_2.push(gid, e, Some(&a_projected));
                }
            }
            // pure forward
            let edges: Vec<&Edge> = get_forward_pure(
                &self.trans[gid],
                history.histories[min_rm_path[0]],
                min_label,
                &history,
            );
            if !edges.is_empty() {
                for it in &edges {
                    let root_1 = new_fwd_root.entry(max_to_code).or_default();
                    let key_2 = &it.e_label;
                    let root_2 = root_1.entry(key_2.clone()).or_default();
                    let key_3 = self.trans[gid].get_vertex(it.to).unwrap().label;
                    let root_3 = root_2.entry(key_3).or_insert(Projected::new(self.avoid_overlap));
                    root_3.push(gid, it, Some(&a_projected));
                }
            }
            // backtracked forward
            for a_rm_path in min_rm_path {
                let edges: Vec<&Edge> = get_forward_rm_path(
                    &self.trans[gid],
                    history.histories[*a_rm_path],
                    min_label,
                    &history,
                );
                if edges.is_empty() {
                    continue;
                }
                for it in &edges {
                    let key_1 = dfs_code.get_dfs(*a_rm_path).from;
                    let root_1 = new_fwd_root.entry(key_1).or_default();
                    let key_2 = &it.e_label;
                    let root_2 = root_1.entry(key_2.clone()).or_default();
                    let key_3 = self.trans[gid].get_vertex(it.to).unwrap().label;
                    let root_3 = root_2.entry(key_3).or_insert(Projected::new(self.avoid_overlap));
                    root_3.push(gid, it, Some(&a_projected));
                }
            }
        }
        (new_fwd_root, new_bck_root)
    }

    /// 停止挖掘函数，其中的支持度算法使用单图模式，如果是多图情况需要用下方的函数
    /// // Check if the pattern is frequent enough, between graphs
    /// let sup: usize = support(projected);
    /// if sup < self.min_sup {
    ///     return true;
    /// }
    fn should_stop_mining(
        &self,
        projected: &Projected,
        dfs_code: &mut DFSCode,
    ) -> bool {
        // Check if the pattern is frequent enough, within graphs
        if !is_inner_support_greater(projected, self.inner_min_sup) {
            return true;
        }
        // Check if the pattern is not min
        if !self.is_min(dfs_code) {
            return true;
        }

        /*
         * In case we have a valid upper bound and our graph already exceeds it,
         * return. Note: we do not check for equality as the DSF exploration may
         * still add edges within an existing sub-graph, without increasing the
         * number of nodes.
         */
        if self.max_pat_max >= self.max_pat_min && dfs_code.count_node() > self.max_pat_max {
            return true;
        }

        false
    }
}

// is_min
impl GSpan {
    // 判断 dfs_code 是否为最小的
    fn is_min(&self, dfs_code: &mut DFSCode) -> bool {
        if dfs_code.dfs_vec.len() == 1 {
            return true;
        }

        let graph_is_min = dfs_code.to_graph(0, self.directed);

        let mut dfs_code_is_min = DFSCode::new();

        // [from_label][e_label][to_label] -> Projected
        // BTreeMap 在 Rust 中会自动根据键进行排序
        let mut root: BTreeMap<usize, BTreeMap<String, BTreeMap<usize, Projected>>> =
            BTreeMap::new();

        for from in &graph_is_min.vertices {
            let edges: Vec<&Edge> = get_forward_edges(&graph_is_min, from);
            for it in &edges {
                let key_1 = it.from_label;
                let root_1 = root.entry(key_1).or_default();
                let key_2 = &it.e_label;
                let root_2 = root_1.entry(key_2.clone()).or_default();
                let key_3 = it.to_label;
                let root_3 = root_2.entry(key_3).or_insert(Projected::new(self.avoid_overlap));
                // 创建初始化子图：一个 Edge 就是一个最小子图
                root_3.push(graph_is_min.id, it, None);
            }
        }

        // 获取最小 [from_label][e_label][to_label] 的组合
        let from_label_map_entry = root.first_key_value().unwrap();
        let from_label_map_value = from_label_map_entry.1;
        let e_label_map_entry = from_label_map_value.first_key_value().unwrap();
        let e_label_map_value = e_label_map_entry.1;
        let to_label_map_entry = e_label_map_value.first_key_value().unwrap();
        let to_label_map_value = to_label_map_entry.1;
        dfs_code_is_min.push(
            0,
            1,
            *from_label_map_entry.0,
            e_label_map_entry.0.clone(),
            *to_label_map_entry.0,
        );

        self.is_min_dfscode(
            to_label_map_value,
            dfs_code,
            &mut dfs_code_is_min,
            &graph_is_min,
        )
    }

    /**
     * 根据当前的 DFSCode 序列重构出图
     * 以边序列遍历方式递归构造这幅图的最小 min-DFSCode
     * 每一步递归过程都对 DFSCode 序列和 min-DFSCode 序列进行对比，一旦有某个 DFSCode 不同，那么这个 DFSCode 就不是最小的，可以剪枝
     */
    fn is_min_dfscode(
        &self,
        projected: &Projected,
        dfs_code: &DFSCode,
        dfs_code_is_min: &mut DFSCode,
        graph_is_min: &Graph,
    ) -> bool {
        let min_rm_path = dfs_code_is_min.build_rm_path();
        let max_to_code = dfs_code_is_min
            .get_dfs(min_rm_path[0])
            .to;

        {
            // backward 情况下是否最小: [e_label] -> Projected
            let (root, new_to) =
                self.backward_expand(projected, dfs_code_is_min, graph_is_min, &min_rm_path);

            if let Some(mut root) = root {
                let e_label_map_entry = root.first_entry().unwrap();
                dfs_code_is_min.push(
                    max_to_code,
                    new_to,
                    Vertex::NIL_V_LABEL,
                    e_label_map_entry.key().clone(),
                    Vertex::NIL_V_LABEL,
                );
                let len = dfs_code_is_min.dfs_vec.len();
                if dfs_code
                    .get_dfs(len - 1)
                    .ne(dfs_code_is_min.get_dfs(len - 1))
                {
                    return false;
                }
                return self.is_min_dfscode(
                    e_label_map_entry.get(),
                    dfs_code,
                    dfs_code_is_min,
                    graph_is_min,
                );
            }
        }

        {
            // forward 情况下是否最小
            let (root, new_from) = self.forward_expand(
                projected,
                dfs_code_is_min,
                graph_is_min,
                &min_rm_path,
                max_to_code,
            );

            if let Some(root) = root {
                let (e_label_map_key, to_label_map_key, to_label_map_value) =
                    self.get_first_entry_of_e_to_p(&root);
                dfs_code_is_min.push(
                    new_from,
                    max_to_code + 1,
                    Vertex::NIL_V_LABEL,
                    e_label_map_key.into(),
                    to_label_map_key.into(),
                );

                let len: usize = dfs_code_is_min.dfs_vec.len();
                if dfs_code
                    .get_dfs(len - 1)
                    .ne(dfs_code_is_min.get_dfs(len - 1))
                {
                    return false;
                }
                return self.is_min_dfscode(
                    to_label_map_value,
                    dfs_code,
                    dfs_code_is_min,
                    graph_is_min,
                );
            }
        }
        true
    }

    fn backward_expand<'a>(
        &self,
        projected: &'a Projected,
        dfs_code_is_min: &mut DFSCode,
        graph_is_min: &'a Graph,
        min_rm_path: &Vec<usize>,
    ) -> (Option<BTreeMap<String, Projected<'a>>>, usize) {
        let mut root: Option<BTreeMap<String, Projected>> = None;
        let mut new_to: usize = 0;
        // 逆序获取 min_rm_path
        // min_rm_path 原本是从大到小的 dfs_vec 索引，逆过来就是从小到大
        for i in (1..min_rm_path.len()).rev() {
            root = self.generate_e_p_map(projected, graph_is_min, &min_rm_path, i);
            if root.is_some() {
                new_to = dfs_code_is_min.get_dfs(min_rm_path[i]).from;
                break;
            }
        }
        (root, new_to)
    }

    fn forward_expand<'a>(
        &self,
        projected: &'a Projected,
        dfs_code_is_min: &mut DFSCode,
        graph_is_min: &'a Graph,
        min_rm_path: &Vec<usize>,
        max_to_code: usize,
    ) -> (
        Option<BTreeMap<String, BTreeMap<usize, Projected<'a>>>>,
        usize,
    ) {
        let min_label = dfs_code_is_min.get_dfs(0).from_label;

        let mut new_from: usize = 0;
        let mut root: Option<BTreeMap<String, BTreeMap<usize, Projected>>> = self
            .generate_e_to_p_map(projected, graph_is_min, |history| {
                let last_rm_path_edge = history.histories[min_rm_path[0]];
                get_forward_pure(graph_is_min, last_rm_path_edge, min_label, &history)
            });

        if root.is_some() {
            new_from = max_to_code;
        } else {
            // min_rm_path 是从大到小的 dfs_vec 索引
            for i in 0..min_rm_path.len() {
                root = self.generate_e_to_p_map(projected, graph_is_min, |history| {
                    let cur_rm_path_edge = history.histories[min_rm_path[i]];
                    get_forward_rm_path(graph_is_min, cur_rm_path_edge, min_label, &history)
                });
                if root.is_some() {
                    new_from = dfs_code_is_min.get_dfs(min_rm_path[i]).from;
                    break;
                }
            }
        }

        (root, new_from)
    }

    // 生成 [e_label] -> Projected 结构的 BTreeMap
    fn generate_e_p_map<'a>(
        &self,
        projected: &'a Projected,
        graph_is_min: &'a Graph,
        min_rm_path: &Vec<usize>,
        i: usize,
    ) -> Option<BTreeMap<String, Projected<'a>>> {
        // [e_label] -> Projected
        let mut root: BTreeMap<String, Projected> = BTreeMap::new();
        // 遍历产物 子图
        for cur in projected.projections.iter() {
            let cur = &**cur;
            let history: History = History::build(graph_is_min, cur);
            // 获取最尾边重点到当前边起点的反向边
            let backward_edge = get_backward(
                graph_is_min,
                history.histories[min_rm_path[i]], // 路径当前边
                history.histories[min_rm_path[0]], // 路径最尾边
                &history,
            );
            if let Some(backward_edge) = backward_edge {
                let key_1 = backward_edge.e_label.clone();
                let root_1: &mut Projected = root.entry(key_1).or_insert(Projected::new(self.avoid_overlap));
                root_1.push(0, backward_edge, Some(cur));
            }
        }
        if root.is_empty() { None } else { Some(root) }
    }

    // 生成 [e_label][to_label] -> Projected 结构的 BTreeMap
    fn generate_e_to_p_map<'a, F>(
        &self,
        projected: &'a Projected,
        graph_is_min: &'a Graph,
        generate_edges: F,
    ) -> Option<BTreeMap<String, BTreeMap<usize, Projected<'a>>>>
    where
        F: Fn(&History) -> Vec<&'a Edge>,
    {
        // [e_label][to_label] -> Projected
        let mut root: BTreeMap<String, BTreeMap<usize, Projected>> = BTreeMap::new();

        for cur in projected.projections.iter() {
            let history: History = History::build(graph_is_min, cur);
            let edges = generate_edges(&history);
            if !edges.is_empty() {
                for it in edges {
                    let key_1 = it.e_label.clone();
                    let root_1 = root.entry(key_1).or_default();
                    let key_2 = graph_is_min.key_opkey[&it.to];
                    let root_2 = root_1.entry(key_2).or_insert(Projected::new(self.avoid_overlap));
                    root_2.push(0, it, Some(cur));
                }
            }
        }
        if root.is_empty() { None } else { Some(root) }
    }

    fn get_first_entry_of_e_to_p<'a>(
        &self,
        root: &'a BTreeMap<String, BTreeMap<usize, Projected>>,
    ) -> (&'a str, usize, &'a Projected<'a>) {
        let e_label_map_entry = root.first_key_value().unwrap();
        let e_label_map_value = e_label_map_entry.1;
        let to_label_map_entry = e_label_map_value.first_key_value().unwrap();
        let to_label_map_value = to_label_map_entry.1;
        (
            e_label_map_entry.0,
            *to_label_map_entry.0,
            to_label_map_value,
        )
    }
}
