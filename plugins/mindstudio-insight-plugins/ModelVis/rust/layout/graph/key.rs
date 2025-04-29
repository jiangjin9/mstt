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

/// ## Performance
/// #### String
/// it's challenging to avoid a large number of clone operations,
/// and performance deteriorates sharply.
/// #### SmartString
/// [`SmartString::clone`] usually copies 24 bytes with [`clone`] everywhere.
/// In addition, [`SmartString`] doesn't derive [`Copy`] trait.
/// #### usize
/// only 8 bytes need to be copied.
/// All parameters are passed by value,
/// and the number of clones in the code is greatly reduced.
/// At the same time, most struct can also derive the [`Copy`] trait.
pub type Key = usize;

#[inline]
pub fn normalize_st(s: Key, t: Key) -> (Key, Key) {
    if t < s { (t, s) } else { (s, t) }
}

pub trait KeyCodecExt {
    fn of(source: Key, target: Key) -> Key;

    fn source(self) -> Key;

    fn target(self) -> Key;

    fn decode(self) -> (Key, Key);
}

/// # Memory Layout
///
/// The **Key** is represented using 64 bits, with the following layout:
///
/// | Field | Size (bits) | Description |
/// |-----------------|-------------|--------------------------------------------------|
/// | Reserved | 16 | Reserved and unused.|
/// | Usable          | 48          | Used to store keys.|
/// |                 |             | - For `NodeKey`, it occupies the higher 24 bits. |
/// |                 |             | - For `EdgeKey`, source and target each occupy 24 bits.|
///
/// This allows handling up to 16 million nodes, which is enough for all scenarios.
impl KeyCodecExt for Key {
    #[inline]
    fn of(source: Key, target: Key) -> Key {
        source.wrapping_shl(24) + target
    }

    #[inline]
    fn source(self) -> Key {
        self >> 24
    }

    #[inline]
    fn target(self) -> Key {
        self & 0xFFFFFF
    }

    #[inline]
    fn decode(self) -> (Key, Key) {
        let s = self >> 24;
        let t = self & 0xFFFFFF;

        (s, t)
    }
}

/// Represents a special marker key in reserved memory space.
///
/// # Memory Layout
/// The key uses the 64-bit memory layout with:
/// - Higher 16 bits: Reserved space (bits 48-63)
/// - Lower 48 bits: Usable space (bits 0-47)
///
/// This constant specifically:
/// - Occupies the first bit (bit 48) in the reserved space
/// - Maintains 16-bit buffer between usable space and reserved markers
///
/// # Design Rationale
/// - Positioned in reserved space to avoid conflicts with valid keys:
///   - Node keys occupy high 24 bits of usable space (bits 24-47)
///   - Edge keys occupy full 48 bits (24b source + 24b target)
/// - Provides safe separation between actual keys and special markers
pub const EMPTY_KEY: Key = 1 << 48;
pub const EMPTY_ROOT: Key = EMPTY_KEY + 1;
