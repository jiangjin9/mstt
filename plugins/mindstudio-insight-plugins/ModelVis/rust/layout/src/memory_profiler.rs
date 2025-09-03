use std::{
    alloc::{GlobalAlloc, Layout, System},
    sync::atomic::{AtomicUsize, Ordering},
    time::Duration,
};

static ALLOCATED: AtomicUsize = AtomicUsize::new(0);
static DEALLOCATED: AtomicUsize = AtomicUsize::new(0);
static ALLOCATION_COUNT: AtomicUsize = AtomicUsize::new(0);
static DEALLOCATION_COUNT: AtomicUsize = AtomicUsize::new(0);

pub fn reset_counters() {
    ALLOCATED.store(0, Ordering::Relaxed);
    DEALLOCATED.store(0, Ordering::Relaxed);
    ALLOCATION_COUNT.store(0, Ordering::Relaxed);
    DEALLOCATION_COUNT.store(0, Ordering::Relaxed);
}

pub fn print_separator(title: &str) {
    println!("\n{}{}=== {} ==={}\n", Colors::BOLD, Colors::FUNCTION, title, Colors::RESET);
}

pub fn print_timing_summary(total_time: Duration) {
    let time_color = if total_time.as_millis() < 100 {
        Colors::TIME_FAST
    } else if total_time.as_millis() < 1000 {
        Colors::TIME_MEDIUM
    } else {
        Colors::TIME_SLOW
    };

    println!(
        "{}{}Total execution time:{} {}{:?}{}",
        Colors::BOLD,
        Colors::LABEL,
        Colors::RESET,
        time_color,
        total_time,
        Colors::RESET
    );
}

pub struct Colors;

impl Colors {
    pub const RESET: &'static str = "\x1b[0m";
    pub const BOLD: &'static str = "\x1b[1m";

    pub const FUNCTION: &'static str = "\x1b[1;36m";
    pub const BRACKET: &'static str = "\x1b[1;33m";

    pub const TIME_FAST: &'static str = "\x1b[32m";
    pub const TIME_MEDIUM: &'static str = "\x1b[33m";
    pub const TIME_SLOW: &'static str = "\x1b[31m";

    pub const MEMORY_LOW: &'static str = "\x1b[32m";
    pub const MEMORY_MEDIUM: &'static str = "\x1b[33m";
    pub const MEMORY_HIGH: &'static str = "\x1b[31m";

    pub const NET_POSITIVE: &'static str = "\x1b[91m";
    pub const NET_ZERO: &'static str = "\x1b[32m";
    pub const NET_NEGATIVE: &'static str = "\x1b[36m";

    pub const LABEL: &'static str = "\x1b[37m";
}

#[derive(Debug, Clone, Copy)]
pub struct MemoryStats {
    pub allocated: usize,
    pub deallocated: usize,
    pub allocation_count: usize,
    pub deallocation_count: usize,
}

impl MemoryStats {
    pub fn net_allocated(&self) -> i64 {
        self.allocated as i64 - self.deallocated as i64
    }
}

impl std::ops::Sub for MemoryStats {
    type Output = MemoryStatsDiff;

    fn sub(self, other: MemoryStats) -> MemoryStatsDiff {
        MemoryStatsDiff {
            allocated: self.allocated.saturating_sub(other.allocated),
            deallocated: self.deallocated.saturating_sub(other.deallocated),
            allocation_count: self.allocation_count.saturating_sub(other.allocation_count),
            deallocation_count: self.deallocation_count.saturating_sub(other.deallocation_count),
        }
    }
}

#[derive(Debug, Clone, Copy)]
pub struct MemoryStatsDiff {
    pub allocated: usize,
    pub deallocated: usize,
    pub allocation_count: usize,
    pub deallocation_count: usize,
}

impl MemoryStatsDiff {
    pub fn net_allocated(&self) -> i64 {
        self.allocated as i64 - self.deallocated as i64
    }
}

pub struct TrackingAllocator;

unsafe impl GlobalAlloc for TrackingAllocator {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        let ptr = System.alloc(layout);
        if !ptr.is_null() {
            ALLOCATED.fetch_add(layout.size(), Ordering::Relaxed);
            ALLOCATION_COUNT.fetch_add(1, Ordering::Relaxed);
        }
        ptr
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout);
        DEALLOCATED.fetch_add(layout.size(), Ordering::Relaxed);
        DEALLOCATION_COUNT.fetch_add(1, Ordering::Relaxed);
    }

    unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {
        let ptr = System.alloc_zeroed(layout);
        if !ptr.is_null() {
            ALLOCATED.fetch_add(layout.size(), Ordering::Relaxed);
            ALLOCATION_COUNT.fetch_add(1, Ordering::Relaxed);
        }
        ptr
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        let new_ptr = System.realloc(ptr, layout, new_size);
        if !new_ptr.is_null() {
            DEALLOCATED.fetch_add(layout.size(), Ordering::Relaxed);
            DEALLOCATION_COUNT.fetch_add(1, Ordering::Relaxed);

            ALLOCATED.fetch_add(new_size, Ordering::Relaxed);
            ALLOCATION_COUNT.fetch_add(1, Ordering::Relaxed);
        }
        new_ptr
    }
}

pub fn get_memory_stats() -> MemoryStats {
    MemoryStats {
        allocated: ALLOCATED.load(Ordering::Relaxed),
        deallocated: DEALLOCATED.load(Ordering::Relaxed),
        allocation_count: ALLOCATION_COUNT.load(Ordering::Relaxed),
        deallocation_count: DEALLOCATION_COUNT.load(Ordering::Relaxed),
    }
}

pub fn print_colored_profile(
    function_name: &str,
    duration: Duration,
    allocated: usize,
    deallocated: usize,
    net: i64,
) {
    let time_color = if duration.as_millis() < 1 {
        Colors::TIME_FAST
    } else if duration.as_millis() < 10 {
        Colors::TIME_MEDIUM
    } else {
        Colors::TIME_SLOW
    };

    let memory_color = if allocated < 1024 {
        Colors::MEMORY_LOW
    } else if allocated < 1024 * 1024 {
        Colors::MEMORY_MEDIUM
    } else {
        Colors::MEMORY_HIGH
    };

    let net_color = if net > 0 {
        Colors::NET_POSITIVE
    } else if net == 0 {
        Colors::NET_ZERO
    } else {
        Colors::NET_NEGATIVE
    };

    let allocated_str = format_number(allocated);
    let deallocated_str = format_number(deallocated);
    let net_str = if net >= 0 {
        format!("+{}", format_number(net as usize))
    } else {
        format!("-{}", format_number((-net) as usize))
    };

    println!(
        "{}{}{} | {}Time: {:?}{} | {}Memory: {} allocated, {} deallocated{} | {}Net: {} bytes{}",
        Colors::FUNCTION,
        function_name,
        Colors::RESET,
        time_color,
        duration,
        Colors::RESET,
        memory_color,
        allocated_str,
        deallocated_str,
        Colors::RESET,
        net_color,
        net_str,
        Colors::RESET
    );
}

fn format_number(num: usize) -> String {
    let num_str = num.to_string();
    let mut result = String::new();
    let len = num_str.len();

    for (i, ch) in num_str.chars().enumerate() {
        if i > 0 && (len - i) % 3 == 0 {
            result.push(',');
        }
        result.push(ch);
    }

    result
}
