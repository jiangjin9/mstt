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
use rustc_hash::FxHashMap;
use super::{ConstraintGraph, LayerGraph};
use crate::{NodeKey, EMPTY_NODEKEY};

impl LayerGraph {
    pub(super) fn add_subgraph_constraints(&self, cg: &mut ConstraintGraph, keys: &[NodeKey]) {
        let mut prev = FxHashMap::default();
        let mut _root_prev = None;

        for key in keys {
            let mut child = self.parent(key).copied();
            let mut _parent = None;
            let mut _prev_child = None;
            while child.is_some() {
                _parent = self.parent(&child.unwrap()).copied();
                if _parent.is_some() {
                    _prev_child = prev.get(&_parent.unwrap()).copied();
                    prev.insert(_parent.unwrap(), child.unwrap());
                } else {
                    _prev_child = _root_prev;
                    _root_prev = child;
                }

                let prev_child = _prev_child.unwrap_or(EMPTY_NODEKEY);
                let child_ = child.unwrap_or(EMPTY_NODEKEY);
                if _prev_child.is_some() && prev_child != child_ {
                    cg.add_edge(prev_child, child_);
                    return;
                }
                child = _parent;
            }
        }
    }
}
