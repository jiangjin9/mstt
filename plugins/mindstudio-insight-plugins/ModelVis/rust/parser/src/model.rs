use ahash::HashMap;
use serde::{Deserialize, Serialize};
use smartstring::alias::String;

#[allow(non_snake_case)]
#[derive(Debug, Serialize, Deserialize)]
pub struct Node {
    pub name: String,
    pub opType: String,
    pub input: Vec<String>,
    pub output: Vec<String>,
    pub shapes: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Edge {
    pub source: String,
    pub target: String,
}

impl Edge {
    pub fn new(s: String, t: String) -> Self {
        Self { source: s, target: t }
    }
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Model {
    pub name: String,
    pub nodes: HashMap<String, Node>,
    // pub edges: Vec<Edge>,
    pub parameters: HashMap<String, String>,
}
