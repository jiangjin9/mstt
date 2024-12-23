#!/bin/bash

# You should set the IP addresses of the nodes in the NODES_IP variable
# Change the IP addresses to the actual IP addresses of your nodes
NODES_IP="${NODES_IP:-192.168.0.1,192.168.0.2}"

# Convert comma-separated NODES_IP to an array nodes_ip
IFS=',' read -r -a nodes_ip <<< "$NODES_IP"


echo "Starting distributed precheck with ${#nodes_ip[@]} nodes"
echo "Master node: ${nodes_ip[0]}"
echo "All nodes: ${nodes_ip[*]}"

output_dir_base="./result/demo_precheck"

# Add timestamp to task name
timestamp=$(date +"%Y%m%d_%H%M%S")
task_name="llama2-demo_${timestamp}"

output_dir="${output_dir_base}/${task_name}"
node_prof_save_dir="${output_dir}/node_prof_save_dir"

# Join array elements with commas
host_ips=$(IFS=,; echo "${nodes_ip[*]}")

# Run precheck with distributed configuration
msprof-analyze precheck start_all \
    --host_ips "${host_ips}" \
    --master_addr "${nodes_ip[0]}" \
    --master_port 29500 \
    --nnodes ${#nodes_ip[@]} \
    --nproc_per_node 8 \
    --output_dir ${output_dir_base} \
    --task_name ${task_name} \
    --node_prof_save_dir ${node_prof_save_dir} \
    --profiling_cmd "OUTPUT_DIR=${output_dir} bash ./examples/scripts/precheck_run_llama2.sh" \
    --static

echo "Precheck completed"
