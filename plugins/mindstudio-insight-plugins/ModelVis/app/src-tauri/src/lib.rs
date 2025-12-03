pub mod commands;
mod errors;

use tauri::{async_runtime, Manager, Window, WindowEvent};
use tauri_plugin_log::{log, Target, TargetKind};
use tokio::runtime::Builder;
use std::sync::{Arc, Mutex};
use tauri_plugin_shell::process::CommandChild;
use tokio::sync::oneshot;
use tokio::sync::oneshot::Receiver;
use crate::commands::analyze_duration::analyze_duration;
use crate::commands::check_path::check_path;
use crate::commands::layout_bin::layout_bin;
use crate::commands::mine_fsg::mine_fsg;
use crate::commands::parse_om_additional_node_info::parse_om_additional_node_info;

pub struct AppState {
    layout_cancel_sender: Mutex<Option<oneshot::Sender<()>>>, // layout_bin 专用：取消令牌（用于中断正在运行的任务）
    layout_sidecar_child: Arc<Mutex<Option<CommandChild>>>, // layout_bin 专用：取消Sidecar（用于中断正在运行的sidecar）
}

impl AppState {
    fn init() -> Self {
        Self {
            layout_cancel_sender: Mutex::new(None),
            layout_sidecar_child: Arc::new(Mutex::new(None)),
        }
    }

    pub fn stop(&self) {
        self.send_cancel_info();
        self.cleanup_sidecar();
    }

    pub fn send_cancel_info(&self) {
        if let Ok(mut guard) = self.layout_cancel_sender.lock() {
            if let Some(sender) = guard.take() {
                let _ = sender.send(());
            }
        }
    }

    pub fn update_cancel_sender(&self) -> Receiver<()> {
        // 1. 创建新的取消通道
        let (cancel_sender, cancel_receiver) = oneshot::channel::<()>();

        // 2. 保存新 sender，用于后续取消
        {
            if let Ok(mut guard) = self.layout_cancel_sender.lock() {
                *guard = Some(cancel_sender);
            }
        }

        cancel_receiver
    }

    fn cleanup_sidecar(&self) {
        if let Ok(mut guard) = self.layout_sidecar_child.lock() {
            if let Some(old_child) = guard.take() {
                log::info!("sidecar kill");
                let _ = old_child.kill();
            }
        }
    }

    pub fn set_sidecar_child(&self, child: CommandChild) {
        if let Ok(mut guard) = self.layout_sidecar_child.lock() {
            *guard = Some(child);
        }
    }
}

fn on_window_event(window: &Window, event: &WindowEvent) {
    // Get a handle to the app so we can get the global state.
    let app_handle = window.app_handle();

    // Lock the mutex to mutably access the state.
    if let WindowEvent::CloseRequested { .. } = event {
        let s = app_handle.state::<AppState>();
        s.stop();
    }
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
        .manage(AppState::init())
        .invoke_handler(tauri::generate_handler![
            check_path, layout_bin, mine_fsg, analyze_duration, parse_om_additional_node_info
        ])
        .on_window_event(on_window_event)
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
