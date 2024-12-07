use std::convert::Into;

use ahash::{HashMap, HashMapExt};
use smartstring::alias::String;

use crate::{Graph, GraphEdgePoint, GraphNode};

static mut UNIQUE_COUNTER: usize = 0;

/// TODO:
/// 1. Remove format!
/// 2. May need to use another global variable, or use a class to avoid frequent memory allocation
/// 3. Use the `itoa` crate to convert numbers to strings.
#[inline]
pub fn unique_id() -> usize {
    unsafe {
        UNIQUE_COUNTER += 1;
        UNIQUE_COUNTER
    }
}

/// Finds the minimum value in a slice of numbers.
///
/// # Arguments
///
/// * `$T` - The type of the elements in the slice.
/// * `$nums` - A slice of numbers to search through.
/// * `$default` - An optional default value to return if the slice is empty.
///
/// # Returns
///
/// The minimum value in the slice, or the default value if the slice is empty.
/// If no default value is provided, it returns the minimum possible value of the type.
///
/// # Examples
///
/// ```
/// let nums = vec![3, 1, 4, 1, 5];
/// assert_eq!(find_min!(i32, &nums, None), 1);
/// assert_eq!(find_min!(i32, &nums, Some(0)), 1);
/// assert_eq!(find_min!(i32, &Vec::<i32>::new(), None), i32::MIN);
/// assert_eq!(find_min!(i32, &Vec::<i32>::new(), Some(0)), 0);
/// ```
///
/// # find_minr & find_maxr
/// They are similar, while nums is a slice of references to numbers.
macro_rules! find_min {
    ($T:ty, $nums:expr, $default:expr) => {{
        let mut ans = match $nums.first() {
            Some(&f) => f,
            None => return $default.unwrap_or(<$T>::MIN),
        };

        for &num in $nums {
            ans = ans.min(num);
        }

        ans
    }};
}

macro_rules! find_minr {
    ($T:ty, $nums:expr, $default:expr) => {{
        let mut ans = match $nums.first() {
            Some(&f) => *f,
            None => return $default.unwrap_or(<$T>::MIN),
        };

        for &&num in $nums {
            ans = ans.min(num);
        }

        ans
    }};
}

macro_rules! find_maxr {
    ($T:ty, $nums:expr, $default:expr) => {{
        let mut ans = match $nums.first() {
            Some(&f) => *f,
            None => return $default.unwrap_or(<$T>::MAX),
        };

        for &&num in $nums {
            ans = ans.max(num);
        }

        ans
    }};
}

#[inline]
pub fn min_i32(nums: &Vec<i32>, default: Option<i32>) -> i32 {
    find_min!(i32, nums, default)
}

#[inline]
pub fn min_f32r(nums: &Vec<&f32>, default: Option<f32>) -> f32 {
    find_minr!(f32, nums, default)
}

#[inline]
pub fn max_f32r(nums: &Vec<&f32>, default: Option<f32>) -> f32 {
    find_maxr!(f32, nums, default)
}

pub fn add_dummy_node(
    graph: &mut Graph,
    mut data: GraphNode,
    node_type: &'static str,
    name: &'static str,
) -> String {
    let mut node_id = format!("{}{}", name, unique_id()).into();
    while graph.has_node(&node_id) {
        node_id = format!("{}{}", name, unique_id()).into();
    }

    data.dummy = Some(node_type);
    graph.set_node(node_id.clone(), Some(data));

    node_id
}

pub fn as_non_compound_graph(g: &mut Graph) -> Graph {
    let mut simplified: Graph = Graph::new(true, false, g.is_multi_graph());
    simplified.set_config(g.config().clone());

    for v in g.nodes() {
        if g.children(&v).is_empty() {
            let node = Some(g.node(&v).cloned().unwrap_or_default());
            simplified.set_node(v, node);
        }
    }

    for e in g.edges() {
        simplified.set_edge_with_obj(&e, g.edge_with_obj(&e).cloned());
    }

    simplified
}

/// TODO: remove this
pub fn transfer_node_edge_labels(source: &Graph, destination: &mut Graph) {
    for v in source.nodes() {
        if source.children(&v).is_empty() {
            destination.set_node(v.clone(), Some(source.node(&v).cloned().unwrap_or_default()));
        }
    }

    for e in source.edges() {
        destination.set_edge_with_obj(&e, source.edge_with_obj(&e).cloned());
    }
}

pub struct Rect {
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
}

/// TODO: Maybe there is no need to calculate intersection points at all
///
/// Draw the line first and then draw the bounding box.
/// If the bounding box has a fill color, the line will not be visible
pub fn intersect_rect(
    Rect { x, y, width, height }: &Rect,
    point: &GraphEdgePoint,
) -> GraphEdgePoint {
    let mut dx = point.x - x;
    let mut dy = point.y - y;
    let w = width / 2.0;
    let h = height / 2.0;

    // TODO: should panic
    if dx == 0.0 && dy == 0.0 {
        dx = 1.0;
        dy = 1.0;
    }

    let (sx, sy) = if (dy.abs() * w) > (dx.abs() * h) {
        if dy < 0.0 { (-h * dx / dy, -h) } else { (h * dx / dy, h) }
    } else {
        if dx < 0.0 { (-w, -w * dy / dx) } else { (w, w * dy / dx) }
    };

    GraphEdgePoint { x: x + sx, y: y + sy }
}

pub fn build_layer_matrix(g: &Graph) -> Vec<Vec<String>> {
    let mut matrix: Vec<Vec<String>> = (0..=max_rank(g)).map(|_| vec![]).collect();

    for v in &g.nodes() {
        let node = g.node(v).unwrap();
        let rank = node.rank as usize;
        matrix[rank][node.order] = v.clone();
    }

    matrix
}

/// Obtaining ranks is repetitive and cumbersome
pub fn normalize_ranks(graph: &mut Graph) {
    let node_ids = graph.nodes();
    let node_ranks: Vec<i32> =
        node_ids.iter().map(|v| graph.node(v).map(|n| n.rank).unwrap()).collect();
    let min = min_i32(&node_ranks, Some(0));

    for node_id in &node_ids {
        graph.node_mut(node_id).map(|node| {
            if node.rank != 0 {
                node.rank -= min
            }
        });
    }
}

/// TODO: Quite different from `JS` implementation
pub fn remove_empty_ranks(graph: &mut Graph) {
    let nodes: Vec<String> = graph.nodes();
    let offset: i32 =
        nodes.iter().map(|v| graph.node(v).map(|n| n.rank).unwrap()).min().unwrap_or(0);

    let mut layers: HashMap<i32, Vec<String>> = HashMap::new();
    for v in &nodes {
        let rank = graph.node(v).map_or(0, |n| n.rank) - offset;
        layers.entry(rank).or_insert(vec![]).push(v.clone());
    }

    let mut delta = 0;
    let node_rank_factor = graph.config().node_rank_factor as i32;
    for (i, vs) in &layers {
        if vs.is_empty() && i % node_rank_factor != 0 {
            delta -= 1;
        } else if delta != 0 {
            for v in vs {
                graph.node_mut(v).map(|node| node.rank = node.rank + delta);
            }
        }
    }
}

#[inline]
pub fn add_border_node(
    graph: &mut Graph,
    prefix: &'static str,
    rank: i32,
    order: usize,
) -> String {
    let node = GraphNode { rank, order, ..GraphNode::default() };

    add_dummy_node(graph, node, "border", prefix)
}

#[inline]
pub fn max_rank(g: &Graph) -> i32 {
    let mut max = 0;

    for id in &g.nodes() {
        max = max.max(g.node(id).unwrap().rank)
    }

    max
}

#[derive(Debug, Clone)]
pub struct VecPartition<V> {
    pub lhs: Vec<V>,
    pub rhs: Vec<V>,
}

pub fn partition<V: Clone>(collection: &Vec<V>, func: Box<dyn Fn(&V) -> bool>) -> VecPartition<V> {
    let mut lhs = vec![];
    let mut rhs = vec![];

    for val in collection {
        match func(val) {
            true => lhs.push(val.clone()),
            false => rhs.push(val.clone()),
        }
    }

    VecPartition { lhs, rhs }
}
