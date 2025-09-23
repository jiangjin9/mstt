use std::{
    ops,
    ops::{Index, IndexMut},
};

use ahash::{HashMap, HashSet};

use self::{Direction::*, Horizontal::*, Vertical::*};
use crate::NodeKey;

#[derive(Copy, Clone, PartialEq)]
pub(super) enum Horizontal {
    Left,
    Right,
}

#[derive(Copy, Clone, PartialEq)]
pub(super) enum Vertical {
    Top,
    Bottom,
}

#[derive(Copy, Clone, Hash, Eq, PartialEq)]
pub(super) enum Direction {
    TopLeft,
    TopRight,
    BottomLeft,
    BottomRight,
}

impl From<u32> for Direction {
    fn from(value: u32) -> Self {
        match value {
            0 => TopLeft,
            1 => TopRight,
            2 => BottomLeft,
            3 => BottomRight,
            _ => unreachable!(),
        }
    }
}

impl ops::Add<Horizontal> for Vertical {
    type Output = Direction;

    fn add(self, rhs: Horizontal) -> Self::Output {
        match (self, rhs) {
            (Top, Left) => TopLeft,
            (Top, Right) => TopRight,
            (Bottom, Left) => BottomLeft,
            (Bottom, Right) => BottomRight,
        }
    }
}

impl Direction {
    pub(super) fn horizon(self) -> Horizontal {
        match self {
            TopLeft | BottomLeft => Left,
            TopRight | BottomRight => Right,
        }
    }
}

pub(super) type DirectionAlignment = HashMap<NodeKey, f32>;
pub(super) type Alignments = [DirectionAlignment; 4];

impl Index<Direction> for Alignments {
    type Output = DirectionAlignment;

    fn index(&self, index: Direction) -> &Self::Output {
        match index {
            TopLeft => &self[0],
            TopRight => &self[1],
            BottomLeft => &self[2],
            BottomRight => &self[3],
        }
    }
}

impl IndexMut<Direction> for Alignments {
    fn index_mut(&mut self, index: Direction) -> &mut Self::Output {
        match index {
            TopLeft => &mut self[0],
            TopRight => &mut self[1],
            BottomLeft => &mut self[2],
            BottomRight => &mut self[3],
        }
    }
}

#[derive(Debug, Default)]
pub(super) struct Context {
    pub conflicts: HashMap<NodeKey, HashSet<NodeKey>>,
    pub alignments: Alignments,
    pub root: HashMap<NodeKey, NodeKey>,
    pub align: HashMap<NodeKey, NodeKey>,
    pub layering: Vec<Vec<NodeKey>>,
    pub rev_outer: bool,
    pub rev_inner: bool,
}
