#!/bin/bash

# You should set the IP addresses of the nodes in the NODES_IP variable
# Change the IP addresses to the actual IP addresses of your nodes
NODES_IP="7.210.189.120 7.210.189.129"

# Convert NODES_IP to an array nodes_ip
IFS=' ' read -r -a nodes_ip <<< "$NODES_IP"


echo "Starting distributed precheck with ${#nodes_ip[@]} nodes"
echo "Master node: ${nodes_ip[0]}"
echo "All nodes: ${nodes_ip[*]}"

output_dir_base="./result/precheck"

# Add timestamp to task name
timestamp=$(date +"%Y%m%d_%H%M%S")
task_name="llama2-demo_${timestamp}"

output_dir="${output_dir_base}/${task_name}"
node_prof_save_dir="${output_dir}/node_prof_save_dir"

# Run precheck with distributed configuration
python3 -m profiler.precheck \
    --host_ips "${nodes_ip[*]}" \
    --master_addr "${nodes_ip[0]}" \
    --master_port 29500 \
    --nnodes ${#nodes_ip[@]} \
    --nproc_per_node 8 \
    --output_dir ${output_dir_base} \
    --task_name ${task_name} \
    --node_prof_save_dir ${node_prof_save_dir} \
    --profiling_cmd "OUTPUT_DIR=${output_dir} bash ./examples/legacy/llama2/precheck_run_llama2.sh" \
    --static

echo "Precheck completed"
