#!/bin/bash

# install_elk.sh
# Usage:
#   ./install_elk.sh
#   ./install_elk.sh /path/to/settings.xml

set -e  # 遇错立即退出

# 获取脚本所在目录（ModelVis）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PARENT_DIR="$(dirname "$SCRIPT_DIR")"
ELKRUNNER_DIR="$PARENT_DIR/ELKRunner"

# 检查 ELKRunner 是否存在
if [ ! -d "$ELKRUNNER_DIR" ]; then
    echo "❌ ELKRunner directory does not exist: $ELKRUNNER_DIR" >&2
    exit 1
fi

# 处理 settings.xml 参数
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

# 进入 ELKRunner 目录
cd "$ELKRUNNER_DIR"

# 执行 mvn install
echo "🔵 Executing mvn install (installing dependencies)..."
mvn "${MAVEN_ARGS[@]}" install -DskipTests

# 执行 native 编译
echo "🔵 Executing mvn clean -Pnative native:compile..."
mvn "${MAVEN_ARGS[@]}" clean -Pnative native:compile

# 确定目标可执行文件名（Linux/macOS 无 .exe）
NATIVE_EXE="$ELKRUNNER_DIR/target/ELKRunner"
if [ ! -f "$NATIVE_EXE" ]; then
    echo "❌ Generated native executable not found: $NATIVE_EXE" >&2
    exit 1
fi

# 根据平台确定目标文件名
UNAME_OUT="$(uname -s)"
case "${UNAME_OUT}" in
    Linux*)
        TARGET_NAME="elk-x86_64-unknown-linux-gnu"
        ;;
    Darwin*)
        TARGET_NAME="elk-x86_64-apple-darwin"
        ;;
    *)
        echo "❌ Unsupported operating system: $UNAME_OUT" >&2
        exit 1
        ;;
esac

TARGET_BIN_DIR="$SCRIPT_DIR/app/src-tauri/bin"
TARGET_EXE="$TARGET_BIN_DIR/$TARGET_NAME"

# 创建目标目录
mkdir -p "$TARGET_BIN_DIR"

# 复制并重命名
echo "🟢 Copying executable to: $TARGET_EXE"
cp "$NATIVE_EXE" "$TARGET_EXE"

# 确保可执行权限（重要！）
chmod +x "$TARGET_EXE"

echo "✅ Build completed! Executable placed at: $TARGET_EXE"