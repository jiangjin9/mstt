/*
 * Copyright (C) 2025-2025. Huawei Technologies Co., Ltd. All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
use super::LayerGraph;
use crate::NodeKey;

#[derive(Debug, Clone, Copy)]
pub(super) struct Barycenter {
    pub key: NodeKey,
    pub barycenter: f32,
    pub weight: f32,
}

impl LayerGraph {
    pub(super) fn barycenter(&self, movable: &Vec<NodeKey>) -> Vec<Barycenter> {
        movable
            .iter()
            .map(|&key| {
                let inedges = self.in_edges(&key);
                if inedges.is_empty() {
                    return Barycenter { key, barycenter: 0.0, weight: 0.0 };
                }

                let (sum, weight) =
                    inedges.iter().fold((0.0f32, 0.0f32), |(acc_sum, acc_weight), ek| {
                        let order = self.nodes[&ek.source].order as f32;
                        let weight = self.edges[&ek].weight;
                        (acc_sum + weight * order, acc_weight + weight)
                    });
                if weight == 0.0 {
                    Barycenter { key, barycenter: 0.0, weight: 0.0 }
                } else {
                    Barycenter { key, barycenter: sum / weight, weight }
                }

            })
            .collect()
    }
}
