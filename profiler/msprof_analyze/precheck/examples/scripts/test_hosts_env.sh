#!/bin/bash

# 默认值设置
HOST_IPS=${HOST_IPS:-""}
TIMEOUT=${TIMEOUT:-5}

# ANSI 颜色代码
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color
BOLD='\033[1m'

# 检查必需参数
if [ -z "$HOST_IPS" ]; then
    echo -e "${RED}Error: HOST_IPS environment variable is not set${NC}"
    echo -e "Usage: ${BOLD}HOST_IPS='192.168.0.1,192.168.0.2' [CHECK_CANN=1] [TIMEOUT=5] bash $0${NC}"
    exit 1
fi

# 获取CANN信息的函数
get_cann_info() {
    # 尝试多种方式获取CANN信息
    if command -v npu-smi &>/dev/null; then
        npu_info=$(npu-smi info 2>/dev/null)
        driver_version=$(echo "$npu_info" | grep "Driver Version" | awk -F':' '{print $2}' | tr -d ' ')
        firmware_version=$(echo "$npu_info" | grep "Firmware Version" | awk -F':' '{print $2}' | tr -d ' ')
        echo "Driver:$driver_version;Firmware:$firmware_version"
    else
        echo "NPU-SMI Not Found"
    fi
}

# 打印标题
echo -e "\n${BOLD}🔍 Cluster Environment Checker${NC}"
echo -e "Usage: ${BOLD}HOST_IPS='192.168.0.1,192.168.0.2' [CHECK_CANN=1] [TIMEOUT=5] bash $0${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# 获取本机环境信息
echo -e "\n${BOLD}📊 Step 1: Collecting local environment info...${NC}"
echo -e "${BLUE}Detecting Python environment...${NC}"
LOCAL_PYTHON_PATH=$(which python3)
LOCAL_PYTHON_VERSION=$($LOCAL_PYTHON_PATH -V 2>&1)
echo -e "${BLUE}Checking installed packages...${NC}"
LOCAL_MSPROF_VERSION=$($LOCAL_PYTHON_PATH -m pip show msprof-analyze | grep Version | awk '{print $2}')
LOCAL_TORCH_VERSION=$($LOCAL_PYTHON_PATH -m pip show torch | grep Version | awk '{print $2}')
LOCAL_TORCH_NPU_VERSION=$($LOCAL_PYTHON_PATH -m pip show torch_npu | grep Version | awk '{print $2}')

echo -e "\n${BOLD}📌 Local Environment Summary:${NC}"
echo -e "  • Python Path: ${GREEN}$LOCAL_PYTHON_PATH${NC}"
echo -e "  • Python Version: ${GREEN}$LOCAL_PYTHON_VERSION${NC}"
echo -e "  • Msprof-analyze: ${GREEN}v$LOCAL_MSPROF_VERSION${NC}"
echo -e "  • Torch: ${GREEN}v$LOCAL_TORCH_VERSION${NC}"
echo -e "  • Torch_NPU: ${GREEN}v$LOCAL_TORCH_NPU_VERSION${NC}"

# 构建远程检查命令
CHECK_CMD=$(cat << EOF
echo "=== Python Path Check ===" && \
test -f $LOCAL_PYTHON_PATH && \
echo "=== Python Version ===" && \
$LOCAL_PYTHON_PATH -V && \
echo "=== Msprof-analyze Version ===" && \
$LOCAL_PYTHON_PATH -m pip show msprof-analyze | grep Version | awk '{print \$2}' && \
echo "=== Torch Version ===" && \
$LOCAL_PYTHON_PATH -m pip show torch | grep Version | awk '{print \$2}' && \
echo "=== Torch_NPU Version ===" && \
$LOCAL_PYTHON_PATH -m pip show torch_npu | grep Version | awk '{print \$2}' && \
echo "=== TMUX Check ===" && \
which tmux
EOF
)

# 检查每个远程主机
echo -e "\n${BOLD}🔄 Step 2: Checking cluster nodes...${NC}"
IFS=',' read -ra HOSTS <<< "$HOST_IPS"
total_hosts=${#HOSTS[@]}
current_host=0
failed_hosts=()

for host in "${HOSTS[@]}"; do
    ((current_host++))
    echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${BOLD}📡 Checking host [$current_host/$total_hosts]: ${YELLOW}$host${NC}"
    
    # 检查ssh连接
    echo -e "  ⏳ Testing SSH connection..."
    if ! ssh -o BatchMode=yes -o ConnectTimeout=$TIMEOUT $host "exit 0" &>/dev/null; then
        echo -e "  ${RED}❌ SSH connection failed${NC}"
        failed_hosts+=("$host [SSH Failed]")
        continue
    fi
    echo -e "  ${GREEN}✓ SSH connection successful${NC}"

    # 检查Python解释器
    echo -e "  ⏳ Verifying Python interpreter..."
    if ! ssh -o BatchMode=yes -o ConnectTimeout=$TIMEOUT $host "test -f $LOCAL_PYTHON_PATH" &>/dev/null; then
        echo -e "  ${RED}❌ Python interpreter not found at: $LOCAL_PYTHON_PATH${NC}"
        failed_hosts+=("$host [Python Not Found]")
        continue
    fi
    echo -e "  ${GREEN}✓ Python interpreter verified${NC}"

    # 检查环境
    echo -e "  ⏳ Checking environment..."
    remote_output=$(ssh -o BatchMode=yes -o ConnectTimeout=$TIMEOUT $host "$CHECK_CMD" 2>&1)
    if [ $? -ne 0 ]; then
        echo -e "  ${RED}❌ Environment check failed${NC}"
        echo -e "  Error details: $remote_output"
        failed_hosts+=("$host [Check Failed]")
        continue
    fi

    # 解析远程输出
    remote_python_version=$(echo "$remote_output" | awk '/=== Python Version ===/{getline; print}')
    remote_msprof_version=$(echo "$remote_output" | awk '/=== Msprof-analyze Version ===/{getline; print}')
    remote_torch_version=$(echo "$remote_output" | awk '/=== Torch Version ===/{getline; print}')
    remote_torch_npu_version=$(echo "$remote_output" | awk '/=== Torch_NPU Version ===/{getline; print}')
    remote_tmux_path=$(echo "$remote_output" | awk '/=== TMUX Check ===/{getline; print}')

    # 检查结果
    errors=()
    
    [ "$remote_python_version" != "$LOCAL_PYTHON_VERSION" ] && \
        errors+=("Python version mismatch: Local=$LOCAL_PYTHON_VERSION Remote=$remote_python_version")
    
    [ "$remote_msprof_version" != "$LOCAL_MSPROF_VERSION" ] && \
        errors+=("Msprof version mismatch: Local=$LOCAL_MSPROF_VERSION Remote=$remote_msprof_version")
    
    [ "$remote_torch_version" != "$LOCAL_TORCH_VERSION" ] && \
        errors+=("Torch version mismatch: Local=$LOCAL_TORCH_VERSION Remote=$remote_torch_version")
    
    [ "$remote_torch_npu_version" != "$LOCAL_TORCH_NPU_VERSION" ] && \
        errors+=("Torch_NPU version mismatch: Local=$LOCAL_TORCH_NPU_VERSION Remote=$remote_torch_npu_version")
    
    [ -z "$remote_tmux_path" ] && \
        errors+=("TMUX not found")

    if [ ${#errors[@]} -eq 0 ]; then
        echo -e "  ${GREEN}✓ All environment checks passed${NC}"
    else
        echo -e "  ${RED}❌ Environment check failed:${NC}"
        for error in "${errors[@]}"; do
            echo -e "    • ${RED}$error${NC}"
        done
        failed_hosts+=("$host [Version Mismatch]")
    fi
done

# 总结报告
echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BOLD}📋 Final Report${NC}"
if [ ${#failed_hosts[@]} -eq 0 ]; then
    echo -e "${GREEN}✅ All $total_hosts hosts passed environment checks!${NC}"
    exit 0
else
    echo -e "${RED}❌ Environment check failed for ${#failed_hosts[@]} out of $total_hosts hosts:${NC}"
    for failed_host in "${failed_hosts[@]}"; do
        echo -e "  • ${RED}$failed_host${NC}"
    done
    echo -e "\n${YELLOW}💡 Tips:${NC}"
    echo -e "  • Ensure all hosts have the same Python environment"
    echo -e "  • Check if tmux is installed: ${BOLD}sudo apt-get install tmux${NC}"
    echo -e "  • Verify SSH connectivity: ${BOLD}ssh-copy-id user@host${NC}"
    exit 1
fi
