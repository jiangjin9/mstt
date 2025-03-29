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

mod cross_count;
mod init_order;
mod subgraph;

use std::ops::Range;

use crate::{Graph, Key, EMPTY_KEY};

impl Graph {
    pub fn order(&mut self) -> Option<()> {
        let mut matrix = self.init_order()?;
        self.assign_order(&matrix);

        let mut best_cc = f64::INFINITY;
        let mut best: Vec<Vec<Key>> = Vec::new();

        let mut last_best = 0;
        loop {
            if last_best >= 4 {
                break;
            }

            matrix = self.key_matrix();
            let cc = self.cross_count(&mut matrix) as f64;

            if cc < best_cc {
                last_best = 0;
                best = matrix;
                best_cc = cc;
            } else {
                last_best += 1;
            }
        }

        self.assign_order(&best)
    }

    fn assign_order(&mut self, matrix: &[Vec<Key>]) -> Option<()> {
        for keys in matrix {
            for (i, key) in keys.iter().enumerate() {
                self.node_mut(key)?.order = Some(i);
            }
        }

        None
    }
}
