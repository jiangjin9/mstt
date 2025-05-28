// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

use ahash::{HashSet, HashSetExt};

use self::Variant::*;
use crate::{Graph, Key};

enum Variant {
    Array(Vec<Key>),
    Single(Key),
}

impl Graph {
    pub(super) fn longest_path(&mut self) {
        let mut visited = HashSet::new();
        let init = self.in_map.iter().filter(|(_, vec)| vec.is_empty()).map(|(&k, _)| k).collect();
        let mut stack = vec![Array(init)];

        while stack.len() > 0 {
            let curr = stack.last_mut().unwrap();

            match curr {
                Array(arr) => {
                    let k = arr.pop().unwrap();
                    if arr.is_empty() {
                        stack.pop();
                    }

                    if !visited.contains(&k) {
                        visited.insert(k);
                        let children: Vec<Key> =
                            self.out_edges(&k).iter().map(|e| e.target).rev().collect();
                        if children.len() > 0 {
                            stack.push(Single(k));
                            stack.push(Array(children))
                        } else {
                            self.node_mut(&k).unwrap().rank = Some(0);
                        }
                    }
                }
                Single(k) => {
                    let k = k.clone();
                    stack.pop();
                    let mut rank = i32::MAX;

                    for &edge in &self.out_map[&k] {
                        let minlen = self.edge1(edge).unwrap().minlen.unwrap();
                        let target_rank = self.nodes[&edge.target].rank.unwrap();

                        rank = rank.min(target_rank - minlen);
                    }

                    self.node_mut(&k).unwrap().rank = Some(rank);
                }
            }
        }
    }
}
