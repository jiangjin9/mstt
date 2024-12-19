#!/bin/bash

# Define node IPs
nodes_ip1=(
    "${NODE_IP_0:-7.210.189.120}"
    "${NODE_IP_1:-7.210.189.129}"
)

echo "Starting distributed precheck with ${#nodes_ip1[@]} nodes"
echo "Master node: ${nodes_ip1[0]}"
echo "All nodes: ${nodes_ip1[@]}"

# Run precheck with distributed configuration
python3 -m profiler.precheck \
    --host_ips ${nodes_ip1[@]} \
    --master_addr ${nodes_ip1[0]} \
    --master_port 29500 \
    --nnodes ${#nodes_ip1[@]} \
    --nproc_per_node 8 \
    --output_dir ./output \
    --static

echo "Precheck completed"
