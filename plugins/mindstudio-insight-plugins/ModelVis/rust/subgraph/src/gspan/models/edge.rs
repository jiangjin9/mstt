/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::sync::atomic::{AtomicUsize, Ordering};
use smartstring::alias::String;

#[derive(Debug, Clone, Eq, PartialEq)]
pub struct Edge {
    pub id: usize,
    pub from: usize,
    pub to: usize,
    pub from_label: usize,
    pub to_label: usize,
    pub e_label: String,
}

impl Edge {
    pub const NIL_E_LABEL: &'static str = "<NIL>";

    pub fn new(
        from: usize,
        to: usize,
        from_label: usize,
        to_label: usize,
        e_label: Option<String>,
    ) -> Edge {
        static COUNTER: AtomicUsize = AtomicUsize::new(1);
        Edge {
            id: COUNTER.fetch_add(1, Ordering::Relaxed),
            from,
            to,
            from_label,
            to_label,
            e_label: match e_label {
                None => String::from(Self::NIL_E_LABEL),
                Some(value) => value,
            },
        }
    }
}
