pub mod commands;
mod errors;

use tauri::async_runtime;
use tauri_plugin_log::{Target, TargetKind};
use tokio::runtime::Builder;
use tokio::sync::{oneshot, Mutex};
use crate::commands::analyze_duration::analyze_duration;
use crate::commands::layout_bin::layout_bin;
use crate::commands::mine_fsg::mine_fsg;

// layout_bin 专用：取消令牌（用于中断正在运行的任务）
pub struct LayoutCancelHandle {
    sender: Mutex<Option<oneshot::Sender<()>>>,
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    // 自定义 Tokio Runtime，设置更大的线程栈
    let runtime = Builder::new_multi_thread()
        .enable_all()
        .thread_stack_size(8 * 1024 * 1024) // 设置为 8MB（每个 async worker 线程）
        .max_blocking_threads(32)
        .build()
        .expect("Failed to build Tokio runtime");

    // 将自定义 runtime 设置为 Tauri 的异步运行时
    async_runtime::set(runtime.handle().clone());

    tauri::Builder::default()
        .plugin(tauri_plugin_log::Builder::new()
            .targets([
                Target::new(TargetKind::Stdout),
                Target::new(TargetKind::LogDir { file_name: None }), // 使用默认文件名
            ])
            .timezone_strategy(tauri_plugin_log::TimezoneStrategy::UseLocal) // 使用本地时间
            .build())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_shell::init())
        .manage(LayoutCancelHandle {
            sender: Mutex::new(None),
        })
        .invoke_handler(tauri::generate_handler![layout_bin, mine_fsg, analyze_duration])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
