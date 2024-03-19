import subprocess
import argparse
import os
import time
from datetime import datetime
from datetime import timezone


class BindCoreManager():
    DEFAULT_FIND_RUNNING_PID_TIMES = 5

    def __init__(self):
        self.npu_id_list = []
        self.running_pid_on_npu = {}
        self.find_running_pid_times = self.DEFAULT_FIND_RUNNING_PID_TIMES
        self.npu_affinity_cpu_dict = {}
        self.log_file = self._init_log_file()

    def _init_log_file(self):
        now_time = datetime.now(tz=timezone.utc)
        file_name = 'bind_core_' + \
                    str(now_time.year) + '_' + \
                    str(now_time.month) + '_' + \
                    str(now_time.day) + '_' + \
                    str(now_time.hour) + '_' + \
                    str(now_time.minute) + '_' + \
                    str(now_time.second) + '.log'
        return file_name

    def print_log_to_file(self, msg: str):
        with open(self.log_file, mode='a', encoding='utf-8') as f:
            f.write(msg + '\n')

    def _get_all_npu_id(self) -> None:
        get_npu_info_cmd = 'npu-smi info -l'
        get_npu_info_process = subprocess.run(get_npu_info_cmd.split(), shell=False, capture_output=True)
        get_npu_id_cmd = 'grep ID'
        get_npu_id_process = subprocess.run(get_npu_id_cmd.split(), shell=False, input=get_npu_info_process.stdout, capture_output=True)
        res = get_npu_id_process.stdout.decode('utf-8').split()
        for i in res:
            if i.isdigit():
                self.npu_id_list.append(int(i))
        self.print_log_to_file(f'[INFO] NPU total id list: {self.npu_id_list}')

    def _get_npu_affinity(self) -> bool:
        cpu_num = os.cpu_count()
        cpu_num_for_each_npu = cpu_num // len(self.npu_id_list)
        get_npu_topo_cmd = 'npu-smi info -t topo'
        p = subprocess.run(get_npu_topo_cmd.split(), shell=False, capture_output=True)
        res = p.stdout.decode('utf-8').split()
        if not res:
            print('[ERROR] Failed to run get npu affinity info, please check if driver version support cmd npu-smi info -t topo')
            return False

        i = 0
        for v in res:
            if '-' in v:
                cpu_list = v.split('-')
                if int(cpu_list[1]) - int(cpu_list[0]) == cpu_num_for_each_npu - 1:
                    cpu_list[1] = str(int(cpu_list[1]) + cpu_num_for_each_npu)
                self.npu_affinity_cpu_dict[self.npu_id_list[i]] = cpu_list[0] + '-' + cpu_list[1]
                i += 1
        
        for k in self.npu_affinity_cpu_dict.keys():
            self.print_log_to_file('[INFO] Affinity CPU list {} for NPU {}'.format(self.npu_affinity_cpu_dict[k], k))
        return True

    def get_running_pid_on_npu(self) -> bool:
        no_running_pids_on_npu_msg = '[INFO] Now there is no running process on all NPUs, stop bind cores'
        self.print_log_to_file('[INFO] Begin to find running process on all NPUs')
        # get running process on NPUs
        for times in range(self.find_running_pid_times):
            if_find_pid = False
            for npu_id in self.npu_id_list:
                get_npu_pids_cmd = 'npu-smi info -t proc-mem -i {} -c 0'.format(npu_id)
                get_npu_pids_process = subprocess.run(get_npu_pids_cmd.split(), shell=False, capture_output=True)
                res = get_npu_pids_process.stdout.decode('utf-8').split()
                pid_list = []
                for value in res:
                    if value.startswith('id:'):
                        pid = value.split(':')[1]
                        pid_list.append(pid)
                        if_find_pid = True
                self.running_pid_on_npu[npu_id] = list(set(pid_list))

            if not if_find_pid:
                self.print_log_to_file('[WARNING] Found no running process on all NPUs, retry times: {}, wait for 10 s'.format(times + 1))
                time.sleep(10)

        # delete repeat pid
        for npu_id in self.npu_id_list:
            if npu_id not in self.running_pid_on_npu:
                continue
            pids_on_npu = self.running_pid_on_npu[npu_id]
            for pid in pids_on_npu:
                for npu_id_with_pids, pids in self.running_pid_on_npu.items():
                    if npu_id == npu_id_with_pids:
                        continue
                    if pid in pids:
                        pids_on_npu.remove(pid)

        if_running_process = False
        for npu_id, pids in self.running_pid_on_npu.items():
            if not bool(pids):
                self.print_log_to_file('[INFO] There is no running process on NPU {}'.format(npu_id))
            else:
                self.print_log_to_file('[INFO] Succeed to find running process {} on NPU {}'.format(pids, npu_id))
                if_running_process = True
        if not if_running_process:
            print(no_running_pids_on_npu_msg)
        return if_running_process

    def get_npu_info(self) -> bool:
        try:
            self._get_all_npu_id()
            if not self._get_npu_affinity():
                return False
        except subprocess.CalledProcessError:
            return False
        return True

    def get_process_affinity(self, pid: int) -> list:
        try:
            get_process_affinity_cmd = 'taskset -pc {}'.format(pid)
            p = subprocess.run(get_process_affinity_cmd.split(), shell=False, capture_output=True)
            res = p.stdout.decode('utf-8').split()
        except subprocess.CalledProcessError:
            print('[ERROR] Failed to find process affinity')
            return []
        return res[len(res) - 1]
    
    def run_bind_core(self):
        if not self.running_pid_on_npu:
            return
        for k, pid_list in self.running_pid_on_npu.items():
            cpu_list = self.npu_affinity_cpu_dict[k].split('-')
            start_cpu_id = cpu_list[0]
            end_cpu_id = cpu_list[1]

            for pid in pid_list:
                # if process has set to right affinity, continue
                current_affinity_cpu_list = self.get_process_affinity(pid)
                if not current_affinity_cpu_list:
                    continue
                current_cpu_list = current_affinity_cpu_list.split('-')
                if current_cpu_list and current_cpu_list[0] == start_cpu_id and current_cpu_list[1] == end_cpu_id:
                    continue
                try:
                    self.print_log_to_file('[INFO] Begin to bind cores for process {} on NPU {}'.format(pid, k))
                    set_affinity_cpu_cmd = 'taskset -pc {}-{} {}'.format(start_cpu_id, end_cpu_id, pid)
                    p = subprocess.run(set_affinity_cpu_cmd.split(), shell=False, capture_output=True)
                    self.print_log_to_file(p.stdout.decode('utf-8'))
                except subprocess.CalledProcessError:
                    print('[ERROR] Failed to bind process {} on NPU {} with cpu cores list {}'.format(pid, k, self.npu_affinity_cpu_dict[k]))
            
                self.print_log_to_file('[INFO] Succeed to bind process {} on NPU {} with cpu cores list {}'.format(pid, k, self.npu_affinity_cpu_dict[k]))

    def args_parse(self):
        bind_wait_core_time = 0
        parser = argparse.ArgumentParser(description='This is a sample program.')
        parser.add_argument('-t', '--time', type=int, metavar='', nargs='+', help='Wait time before bind cores that you want to set. The unit is \'s\'')
        parser.add_argument('-app', '--application', metavar='', nargs='+', help='Training or inference command that you want to run.')
        args = parser.parse_args()
        if args.application:
            application_cmd = ' '.join(args.application)
            self.launch_process(application_cmd)
            time.sleep(10)
        if args.time:
            bind_wait_core_time = int(args.time[0])

        # if time is set, wait for setting time before bind cores
        if bind_wait_core_time != 0:
            time.sleep(bind_wait_core_time)

    def launch_process(self, cmd: list):
        self.print_log_to_file('[INFO] Start to execute cmd: {}'.format(cmd))
        try:
            subprocess.Popen(cmd.split(), shell=False)
        except subprocess.CalledProcessError:
            raise RuntimeError(f'Failed to run cmd: {cmd}')


if __name__ == '__main__':
    print('[INFO] Begin to run bind-cores script...')
    bind_core_manager = BindCoreManager()
    bind_core_manager.args_parse()

    if not bind_core_manager.get_npu_info():
        print('[ERROR] Failed to get current npus info')
        exit()

    if not bind_core_manager.get_running_pid_on_npu():
        exit()
    bind_core_manager.run_bind_core()
    print('[INFO] End to run bind-cores script')


