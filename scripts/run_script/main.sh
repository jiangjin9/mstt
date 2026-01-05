#!/bin/bash
# install.sh - 安装脚本

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 打印彩色信息
info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否已安装
check_installation() {
    if [[ -d "$INSTALL_DIR" ]]; then
        if [[ "$SILENT_MODE" != "true" ]]; then
            echo -n "目录 $INSTALL_DIR 已存在，是否覆盖？ (y/N): "
            read -r response
            if [[ ! "$response" =~ ^[Yy]$ ]]; then
                info "安装已取消"
                exit 0
            fi
        fi
        warn "将覆盖现有安装: $INSTALL_DIR"
    fi
}

# 创建安装目录
create_install_dir() {
    info "创建安装目录: $INSTALL_DIR"

    # 尝试创建目录
    if ! mkdir -p "$INSTALL_DIR"; then
        # 如果创建失败，可能需要 sudo
        warn "需要权限创建目录 $INSTALL_DIR"
        if command -v sudo >/dev/null 2>&1; then
            sudo mkdir -p "$INSTALL_DIR"
            SUDO_USED=true
        else
            error "无法创建目录，请检查权限"
            exit 1
        fi
    fi
}

# 主安装函数
main_install() {
    # 设置安装目录
    INSTALL_DIR=$(default_install_path)

    if [[ "$SILENT_MODE" != "true" ]]; then
        echo "========================================="
        echo "    mstt 安装程序"
        echo "========================================="
        echo "安装目录: $INSTALL_DIR"
        echo ""
    fi

    # 检查是否已安装
    check_installation

    # 创建安装目录
    create_install_dir

    info "正在安装文件..."

    # 复制文件到安装目录
    if [[ "$SUDO_USED" == "true" ]]; then
        sudo cp -r "$PWD"/* "$INSTALL_DIR"/
        sudo chown -R $(id -u):$(id -g) "$INSTALL_DIR"
    else
        cp -r "$PWD"/* "$INSTALL_DIR"/
    fi

    info "安装完成！"
    info "安装目录: $INSTALL_DIR"
}


function default_install_path() {
    local _install_path
    local _home_path=`eval echo "~"`
    _home_path=`echo "${_home_path}" | sed "s/\/*$//g"`
    _install_path="${_home_path}/Ascend"
    echo "${_install_path}"
}

# 主函数
main() {
    # 执行安装
    main_install

    # 清理（makeself 会自动清理临时目录）
    exit 0
}

# 执行主函数
main
