#!/bin/bash

# install_elk.sh
# Usage:
#   ./install_elk.sh
#   ./install_elk.sh /path/to/settings.xml

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

MODELVIS_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"
PROJECT_ROOT="$(dirname "$MODELVIS_DIR")"
ELKRUNNER_DIR="$PROJECT_ROOT/ELKRunner"

# 检查 ELKRunner 是否存在
if [ ! -d "$ELKRUNNER_DIR" ]; then
    echo "❌ ELKRunner directory does not exist: $ELKRUNNER_DIR" >&2
    exit 1
fi

# 后续逻辑保持不变...
MAVEN_ARGS=()
if [ $# -eq 1 ]; then
    SETTINGS_PATH="$1"
    if [ -f "$SETTINGS_PATH" ]; then
        echo "🟡 Using specified Maven settings file: $SETTINGS_PATH"
        MAVEN_ARGS+=("-s" "$SETTINGS_PATH")
    else
        echo "❌ Specified settings file does not exist: $SETTINGS_PATH" >&2
        exit 1
    fi
else
    echo "ℹ️ No settings file specified; using default Maven configuration."
fi

# === 架构检测 ===
UNAME_SYS="$(uname -s)"
UNAME_ARCH="$(uname -m)"

case "${UNAME_ARCH}" in
    x86_64)
        RUST_ARCH="x86_64"
        ;;
    aarch64|arm64)
        RUST_ARCH="aarch64"
        ;;
    armv7l|armv8l)
        echo "❌ ARM 32-bit (e.g., armv7l) is not supported by Tauri." >&2
        exit 1
        ;;
    *)
        echo "❌ Unsupported CPU architecture: $UNAME_ARCH" >&2
        exit 1
        ;;
esac

case "${UNAME_SYS}" in
    Linux*)
        TARGET_NAME="elk-${RUST_ARCH}-unknown-linux-gnu"
        ;;
    Darwin*)
        TARGET_NAME="elk-${RUST_ARCH}-apple-darwin"
        ;;
    MINGW*)
        TARGET_NAME="elk-${RUST_ARCH}-pc-windows-msvc"
        ;;
    *)
        echo "❌ Unsupported operating system: $UNAME_SYS" >&2
        exit 1
        ;;
esac

TARGET_BIN_DIR="$MODELVIS_DIR/app/src-tauri/bin"
TARGET_EXE="$TARGET_BIN_DIR/$TARGET_NAME"

mkdir -p "$TARGET_BIN_DIR"

(
    cd "$ELKRUNNER_DIR" || exit 1

    echo "🔵 Executing mvn install..."
    mvn "${MAVEN_ARGS[@]}" install -DskipTests

    NATIVE_EXE="./target/ELKRunner"
    if [ ! -f "$NATIVE_EXE" ]; then
        echo "❌ Generated native executable not found: $NATIVE_EXE" >&2
        exit 1
    fi

    echo "🟢 Copying executable to: $TARGET_EXE"
    cp "$NATIVE_EXE" "$TARGET_EXE"
    chmod +x "$TARGET_EXE"
)

echo "✅ Build completed! Executable placed at: $TARGET_EXE"