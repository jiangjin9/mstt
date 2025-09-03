use super::{Context, Direction, Direction::*, DirectionAlignment, Horizontal::*};
use crate::{LayoutGraph, PositionGraph};

fn extent(map: &DirectionAlignment) -> (f32, f32) {
    let mut min = f32::INFINITY;
    let mut max = f32::NEG_INFINITY;

    for &value in map.values() {
        min = min.min(value);
        max = max.max(value);
    }

    (min, max)
}

impl Context {
    pub(super) fn min_direction(&self, graph: &PositionGraph) -> (Direction, f32, f32) {
        let (dir, alignment) = self
            .alignments
            .iter()
            .enumerate()
            .min_by_key(|(_, a)| {
                let mut min = f32::INFINITY;
                let mut max = f32::NEG_INFINITY;

                for (key, x) in a.iter() {
                    let half_width = graph.nodes[&key].width * 0.5;
                    min = min.min(x - half_width);
                    max = max.max(x + half_width);
                }

                (max - min).to_bits()
            })
            .unwrap();

        let (min, max) = extent(alignment);

        (Direction::from(dir as u32), min, max)
    }

    pub(super) fn align_coordinates(&mut self, graph: &PositionGraph) {
        let (direction, min, max) = self.min_direction(graph);

        for dir in [TopLeft, TopRight, BottomLeft, BottomRight] {
            if dir != direction {
                let alignment = &mut self.alignments[dir];
                let (vals_min, vals_max) = extent(alignment);

                let delta = match direction.horizon() {
                    Left => min - vals_min,
                    Right => max - vals_max,
                };

                if delta != 0.0 {
                    alignment.values_mut().for_each(|x| *x += delta)
                }
            }
        }
    }

    pub(super) fn balance(&self, graph: &mut PositionGraph, src: &mut LayoutGraph) {
        let vals = &self.alignments[TopLeft];

        for key in vals.keys() {
            let mut coord = [
                self.alignments[TopLeft][key],
                self.alignments[TopRight][key],
                self.alignments[BottomLeft][key],
                self.alignments[BottomRight][key],
            ];

            coord.sort_by_key(|a| a.to_bits());

            let tgt = src.nodes.get_mut(key).unwrap();
            tgt.x = (coord[1] + coord[2]) * 0.5;
            tgt.y = graph.nodes[key].y;
        }
    }
}
