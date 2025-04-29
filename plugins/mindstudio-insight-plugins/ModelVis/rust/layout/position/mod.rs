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

mod align;
mod block_graph;
mod conflict;
mod context;
mod xy;

use block_graph::*;
use context::*;

use crate::Graph;

impl Graph {
    pub(super) fn position(&mut self) -> Option<()> {
        let mut ncg: Graph = self.as_non_compound();

        let mut ctx = Context::default();
        ncg.position_y();
        ncg.position_x(&mut ctx);

        for (key, &x) in &ctx.balanced {
            let node = self.node_mut(key)?;
            node.x = x;
            node.y = ncg.nodes[key].y;
        }

        None
    }
}
