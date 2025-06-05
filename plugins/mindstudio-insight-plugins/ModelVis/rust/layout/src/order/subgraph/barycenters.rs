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

use super::Barycenter;
use crate::{Graph, Key};

impl Graph {
    pub(super) fn barycenters(&self, movable: &[Key]) -> Vec<Barycenter> {
        movable
            .iter()
            .map(|&key| {
                if self.edge_values.is_empty() {
                    return Barycenter { key, barycenter: None, weight: None };
                }

                let (sum, weight) = self
                    .edge_values
                    .values()
                    .try_fold((0.0, 0.0), |(sum, weight), edge| {
                        let w = edge.weight?;
                        let order = self.node(&edge.source)?.order? as f32;
                        Some((sum + w * order, weight + w))
                    })
                    .unwrap();

                return Barycenter { key, barycenter: Some(sum / weight), weight: Some(weight) };
            })
            .collect()
    }
}
