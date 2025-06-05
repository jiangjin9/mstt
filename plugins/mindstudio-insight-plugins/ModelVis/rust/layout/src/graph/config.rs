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

use super::{Acyclicer, Acyclicer::NoAcyclicer, RankDir, RankDir::TB, Ranker, Ranker::TightTree};

#[derive(Debug, Copy, Clone)]
pub struct GraphConfig {
    pub nodesep: f32,
    pub edgesep: f32,
    pub ranksep: f32,
    pub rankdir: RankDir,
    pub acyclicer: Acyclicer,
    pub ranker: Ranker,
    pub node_rank_factor: f32,
}

impl Default for GraphConfig {
    fn default() -> Self {
        Self {
            nodesep: 20.0,
            edgesep: 20.0,
            ranksep: 20.0,
            rankdir: TB,
            acyclicer: NoAcyclicer,
            ranker: TightTree,
            node_rank_factor: 0.0,
        }
    }
}
