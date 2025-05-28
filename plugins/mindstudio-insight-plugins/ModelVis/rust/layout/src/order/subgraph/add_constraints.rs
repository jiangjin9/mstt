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

use ahash::{HashMap, HashMapExt};

use crate::{Graph, Key};

impl Graph {
    pub(crate) fn add_constraints(&self, cg: &mut Graph, keys: &[Key]) {
        let mut prev_map: HashMap<Key, Key> = HashMap::new();
        let mut prev_root: Option<Key> = None;

        for key in keys {
            let mut current = self.parent(key);

            while let Some(child) = current {
                match self.parent(&child) {
                    Some(parent) => {
                        if let Some(&prev_child) = prev_map.get(&parent) {
                            if prev_child != child {
                                cg.set_edge(prev_child, child, None);
                                return;
                            }
                        }
                        prev_map.insert(parent, child);
                    }
                    None => {
                        if let Some(prev_child) = prev_root {
                            if prev_child != child {
                                cg.set_edge(prev_child, child, None);
                                return;
                            }
                        }
                        prev_root = Some(child);
                    }
                }
                current = self.parent(&child);
            }
        }
    }
}
