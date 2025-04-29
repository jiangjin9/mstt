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

use crate::{Edge, Graph};

/// The slack is defined as the
/// difference between the length of the edge and its minlen.
impl Graph {
    pub(super) fn slack(&self, edge: Edge) -> i32 {
        let source_rank = self.nodes[&edge.source].rank.unwrap();
        let target_rank = self.nodes[&edge.target].rank.unwrap();
        let minlen = self.edge_values[&edge.to_key()].minlen.unwrap();
        target_rank - source_rank - minlen
    }
}
