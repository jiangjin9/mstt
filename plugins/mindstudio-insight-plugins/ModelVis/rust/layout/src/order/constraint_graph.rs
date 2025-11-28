use crate::{keyof, EdgeKey, NodeKey};

#[derive(Default)]
pub(super) struct ConstraintGraph {
    pub edges: Vec<EdgeKey>,
}

impl ConstraintGraph {
    pub fn add_edge(&mut self, source: NodeKey, target: NodeKey) {
        let ek = keyof(source, target);
        self.edges.push(ek);
    }
}
