use std::{
    hash::{Hash, Hasher},
    sync::atomic::{AtomicU32, Ordering},
};

use smallvec::SmallVec;

pub type NodeKey = u32;

pub const GRAPH_NODE: NodeKey = u32::MAX;
pub const EMPTY_NODEKEY: NodeKey = u32::MAX - 1;

static UNIQUE_COUNTER: AtomicU32 = AtomicU32::new(u32::MAX - 2);

pub fn unique_id() -> NodeKey {
    UNIQUE_COUNTER.fetch_sub(1, Ordering::Relaxed)
}

#[derive(Debug, Clone, Copy, Default, Eq, PartialEq)]
pub struct EdgeKey {
    pub source: NodeKey,
    pub target: NodeKey,
}

impl Hash for EdgeKey {
    fn hash<H: Hasher>(&self, state: &mut H) {
        let combined = ((self.source as u64) << 32) | (self.target as u64);
        combined.hash(state);
    }
}

pub fn keyof(source: NodeKey, target: NodeKey) -> EdgeKey {
    EdgeKey { source, target }
}

#[derive(Default, Debug, Clone, Copy, Eq, PartialEq)]
#[repr(u8)]
pub enum Dummy {
    Root,
    Edge,
    EdgeProxy,
    Border,
    SelfEdge,
    #[default]
    None
}

#[derive(Debug, Clone, Copy, Default)]
pub struct RankLimit {
    pub min: i32,
    pub max: i32,
}

#[derive(Debug, Clone, Copy, Default)]
pub struct GraphNode {
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
    pub dummy: Dummy,
    pub rank: Option<i32>,
    pub rank_limit: Option<RankLimit>,
    pub order: Option<u32>,
    pub border_at_left: bool,
}

impl GraphNode {
    pub fn of(x: f32, y: f32, width: f32, height: f32) -> GraphNode {
        GraphNode { x, y, width, height, ..GraphNode::default() }
    }
}

#[derive(Debug, Clone, Copy, Default)]
pub struct Point {
    pub x: f32,
    pub y: f32,
}

impl Point {
    #[inline]
    pub fn new(x: f32, y: f32) -> Self {
        Self { x, y }
    }
}

#[derive(Debug, Clone)]
pub struct GraphEdge {
    pub min_len: f32,
    pub weight: f32,
    pub points: Option<SmallVec<Point, 4>>,
}

impl Default for GraphEdge {
    fn default() -> Self {
        Self { min_len: 1.0, weight: 1.0, points: None }
    }
}

impl GraphEdge {
    pub fn with_weight(weight: f32) -> Self {
        Self { min_len: 1.0, weight, points: None }
    }
}

#[derive(Default, Debug, Copy, Clone, Eq, PartialEq)]
pub enum RankDir {
    LR,
    RL,
    #[default]
    TB,
    BT,
}

#[derive(Debug, Clone, Copy)]
pub struct GraphConfig {
    pub node_sep: f32,
    pub edge_sep: f32,
    pub rank_sep: f32,
    pub rank_dir: RankDir,
    pub nesting_root: Option<NodeKey>,
    pub node_rank_factor: Option<f32>,
}

impl Default for GraphConfig {
    fn default() -> Self {
        Self {
            node_sep: 50.0,
            edge_sep: 20.0,
            rank_sep: 50.0,
            rank_dir: RankDir::TB,
            nesting_root: None,
            node_rank_factor: None,
        }
    }
}
