#! /usr/bin/python3
# Copyright 2023 Huawei Technologies Co., Ltd
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import re
import pwd
import sys
import time
import signal
import argparse
import datetime
import subprocess

NPU_IDs = []
RUNNINT_PIDs = {}
NPU_AFFINITY_CPUs = {}
CURRENT_USER = ''
BIND_CORE_RESULT_FILE = ''

signal.signal(signal.SIGCHLD, signal.SIG_IGN)

def create_log_file():
    global BIND_CORE_RESULT_FILE
    time = datetime.datetime.now()
    BIND_CORE_RESULT_FILE = 'bind_core_' + \
                            str(time.year) + '_' + \
                            str(time.month) + '_' + \
                            str(time.day) + '_' + \
                            str(time.hour) + '_' + \
                            str(time.minute) + '_' + \
                            str(time.second) + '_' + '.txt'

def write_log_to_file(str):
    global BIND_CORE_RESULT_FILE
    file = open(BIND_CORE_RESULT_FILE, 'w')
    file.write(str)
    file.close()

def launch_cmd(cmd):
    write_log_to_file('[INFO] Start to launch cmd: {}'.format(cmd))
    subprocess.Popen(cmd, shell=True)
    write_log_to_file('[INFO] Succeed to launch cmd: {}.'.format(cmd))

def args_parse():
    parser = argparse.ArgumentParser(description='Description: Ascend Affinity-CPU-Cores Binding Script.')
    parser.add_argument('-app', '--application', metavar='', nargs='+', help='Training or inference project command that you want to run. If there are more than one argument, write them in \" \".')
    args = parser.parse_args()
    if args.application:
        application_cmd = ' '.join(args.application)
        launch_cmd(application_cmd)
    

def get_current_user():
    global CURRENT_USER
    CURRENT_USER = os.getuid()

def subprocess_cmd(cmd):
    res = ''
    try:
        res = subprocess.getoutput(cmd)
        if re.search("Traceback", res):
            write_log_to_file('[ERROR] Failed to run cmd: {}.'.format(cmd))
    except(Exception, TimeoutError) as err:
        write_log_to_file('[ERROR] Failed to run cmd: {}.'.format(cmd))
    finally:
        pass
    return res

def get_total_npu_ids():
    global NPU_IDs

    NPU_IDs = re.findall(r'\d+', subprocess_cmd('npu-smi info -l | grep "NPU ID"'))
    if not NPU_IDs:
        write_log_to_file('[ERROR] Failed to get npu ids on this device, please check!')
        exit()
    NPU_IDs = list(map(int, NPU_IDs))
    write_log_to_file('[INFO] Total npu ids on this device {}'.format(NPU_IDs))

def get_npu_affinity_cpus():
    global NPU_AFFINITY_CPUs
    global NPU_IDs

    cpu_nums = re.findall(r'\d+', subprocess_cmd('lscpu | grep "CPU(s)"'))
    if not cpu_nums:
        write_log_to_file('[ERROR] Failed to get cpu nums on this device, please check!')
        exit()
    total_cpu_num = int(cpu_nums[0])
    node_nums = re.findall(r'\d+', subprocess_cmd('lscpu | grep "node(s)"'))
    if not node_nums:
        write_log_to_file('[ERROR] Failed to get node nums on this device, please check!')
        exit()
    total_node_num = int(node_nums[0])
    cpu_compensating = int(total_cpu_num / total_node_num)

    npu_topo_info = re.findall(r'\d+-\d+', subprocess_cmd('npu-smi info -t topo'))
    if not npu_topo_info:
        write_log_to_file('[ERROR] Failed to get npu topo info on this device, please check!')
        exit()

    npu_index = 0
    for info in npu_topo_info:
        cpu_list = info.split('-')
        NPU_AFFINITY_CPUs[NPU_IDs[npu_index]] = cpu_list[0] + '-' + str(int(cpu_list[1]) + cpu_compensating)
        npu_index += 1
    for k in NPU_AFFINITY_CPUs.keys:
        write_log_to_file('[INFO] Affinity CPU list {} for NPU {}'.format(NPU_AFFINITY_CPUs[k], k))

# get npu list and affinity CPU info
def get_current_dev_info():
    get_total_npu_ids()
    get_npu_affinity_cpus()

def get_process_user(pid):
    try:
        stat = os.stat(f'/proc/{pid}')
        return stat.st_uid
    except FileNotFoundError:
        return None

#get running pid on npu
def get_running_pids_on_npu():
    global RUNNINT_PIDs
    global NPU_IDs
    write_log_to_file('[INFO] Start to find running pids on all NPUs')
    RUNNINT_PIDs.clear()

    for times in range(5):
        for id in NPU_IDs:
            pids = re.findall(r'id:\d+', subprocess_cmd('npu-smi info -t proc-mem -i {} -c 0'.format(id)))
            if not pids:
                continue
            for pid in pids:
                pid = int(pid.split(':')[1])
                if get_process_user(pid) != CURRENT_USER:
                    continue

                if id not in RUNNINT_PIDs:
                    RUNNINT_PIDs[id] = pid
                else:
                    RUNNINT_PIDs[id].append(pid)
        if RUNNINT_PIDs:
            return True
        write_log_to_file('[WARNING] Find no running process on all NPUs, retry time {}, wait for 5 s'.format(times + 1))
        time.sleep(5)
    print('[WARNING] Find no running process on all NPUs, exit')
    return False

def run_bind_cpu_cores():
    global NPU_IDs
    global NPU_AFFINITY_CPUs
    for npu_id, pid_list in RUNNINT_PIDs.items():
        start_cpu_id, end_cpu_id = NPU_AFFINITY_CPUs[npu_id].split('-')

        for pid in pid_list:
            pid_tree = re.findall(r'(\d+)', subprocess_cmd('pstree {} -p -T'.format(pid)))
            for pid in pid_tree:
                current_affinity_cpu_info = subprocess_cmd('taskset -pc {}'.format(pid))
                if '-' in current_affinity_cpu_info:
                    current_start_cpu, current_end_cpu = re.findall(r'\d+-\d+', current_affinity_cpu_info).split('-')
                    if start_cpu_id == current_start_cpu and end_cpu_id == current_end_cpu:
                        continue
                write_log_to_file('[INFO] Start to bind CPU cores for process {} on NPU {}'.format(pid, npu_id))
                res = subprocess_cmd('taskset -pc {}-{} {}'.format(start_cpu_id, end_cpu_id, pid))
                if 'failed' in res:
                    write_log_to_file('[WARNING] Failed to bind CPU cores for process {} on NPU {}'.format(pid, npu_id))
                write_log_to_file('[INFO] Succeed to bind CPU cores for process {} on NPU {} with CPU {}'.format(pid, npu_id, NPU_AFFINITY_CPUs[npu_id]))

if __name__ == '__main__':
    print('[INFO] Start to run Ascend_affinity_cpu_core_binding script...')
    create_log_file()
    args_parse()
    get_current_user()
    get_current_dev_info()

    while(True):
        ret = get_running_pids_on_npu()
        if not ret:
            exit()
        run_bind_cpu_cores()  
    
