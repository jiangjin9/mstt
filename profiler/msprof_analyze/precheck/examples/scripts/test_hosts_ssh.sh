### SSH 连通性测试
# 保存为 test_hosts_ssh.sh
#!/bin/bash

# 默认值设置
HOST_IPS=${HOST_IPS:-""}
TIMEOUT=${TIMEOUT:-5}

# 检查必需参数
if [ -z "$HOST_IPS" ]; then
    echo "Error: HOST_IPS environment variable is not set"
    echo "Usage: HOST_IPS='192.168.0.1,192.168.0.2' TIMEOUT=5 bash $0"
    exit 1
fi

echo "Testing SSH connections with timeout ${TIMEOUT}s..."
echo "Host list: $HOST_IPS"
echo "-----------------------------------"

# 测试每个主机的SSH连接
failed_hosts=()
IFS=',' read -ra HOSTS <<< "$HOST_IPS"
for host in "${HOSTS[@]}"; do
    echo -n "Testing SSH connection to $host... "
    if ssh -o BatchMode=yes -o ConnectTimeout=$TIMEOUT $host "exit 0" &> /dev/null; then
        echo "Success ✓"
    else
        echo "Failed ✗"
        failed_hosts+=($host)
    fi
done

# 如果有失败的主机，输出设置建议
if [ ${#failed_hosts[@]} -ne 0 ]; then
    echo -e "\n❌ Some hosts are not accessible via SSH"
    echo "Please run these commands to set up passwordless SSH:"
    echo "-----------------------------------"
    for host in "${failed_hosts[@]}"; do
        echo "# 1. If ~/.ssh/id_rsa doesn't exist, generate it"
        echo "[ ! -f ~/.ssh/id_rsa ] && ssh-keygen -t rsa -N '' -f ~/.ssh/id_rsa"
        echo ""
        echo "# 2. Copy your key to remote host"
        echo "ssh-copy-id $USER@$host"
        echo ""
        echo "# 3. Set correct permissions"
        echo "chmod 600 ~/.ssh/id_rsa"
        echo "-----------------------------------"
    done
    exit 1
else
    echo -e "\n✅ All SSH connections successful!"
fi

# 使用方法：
# ```bash
# # 方式1：直接运行（使用默认超时时间5秒）
# HOST_IPS="192.168.0.1,192.168.0.2" bash test_hosts_ssh.sh

# # 方式2：指定超时时间
# HOST_IPS="192.168.0.1,192.168.0.2" TIMEOUT=3 bash test_hosts_ssh.sh
# ```
