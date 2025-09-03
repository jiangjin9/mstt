#![feature(layout_for_ptr)]
#![feature(let_chains)]
extern crate core;

mod acyclic;
mod add_border_segments;
mod coordinate_system;
pub mod graph;
mod iter_ext;
mod macros;
mod memory_profiler;
mod nesting_graph;
mod normalize;
mod order;
mod parent_dummy_chains;
mod position;
mod rank;
mod self_edge;
mod util;

pub use graph::*;
use memory_profiler::TrackingAllocator;

#[global_allocator]
static GLOBAL: TrackingAllocator = TrackingAllocator;

#[perf::profile_lines]
pub fn layout(graph: &mut LayoutGraph) {
    graph.make_space_for_edge_labels();
    graph.remove_self_edges();
    graph.acyclic_run();
    graph.nesting_graph_run();
    graph.rank();
    graph.remove_empty_ranks();
    graph.nesting_graph_cleanup();
    graph.normalize_ranks();
    graph.assign_rank_min_max();
    graph.remove_edge_label_proxies();
    graph.normalize_run();
    graph.parent_dummy_chains();
    graph.add_border_segments();
    graph.order();
    graph.insert_self_edges();
    graph.coordinate_adjust();
    graph.position();
    graph.position_self_edges();
    graph.remove_border_nodes();
    graph.normalize_undo();
    graph.coordinate_undo();
    graph.translate_graph();
    graph.assign_node_intersects();
    graph.acyclic_undo();
}
