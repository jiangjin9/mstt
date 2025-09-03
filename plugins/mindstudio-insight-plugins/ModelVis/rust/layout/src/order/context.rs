use super::LayerGraph;

pub(super) struct Context {
    pub(super) down_layers: Vec<LayerGraph>,
    pub(super) up_layers: Vec<LayerGraph>,
}

impl Context {
    pub(super) fn with_capacity(capacity: usize) -> Self {
        Self { down_layers: Vec::with_capacity(capacity), up_layers: Vec::with_capacity(capacity) }
    }
}
