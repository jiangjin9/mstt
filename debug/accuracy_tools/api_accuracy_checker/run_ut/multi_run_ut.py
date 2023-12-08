import subprocess
import json
import os
import argparse
import glob
import sys
from collections import namedtuple
from ptdbg_ascend.src.python.ptdbg_ascend.common.file_check_util import FileCheckConst, FileChecker, \
    check_file_suffix, check_link, FileOpen
from api_accuracy_checker.compare.compare import Comparator
from api_accuracy_checker.run_ut.run_ut import get_statistics_from_result_csv
from api_accuracy_checker.dump.info_dump import write_json


def split_json_file(input_file, num_splits):
    with FileOpen(input_file, 'r') as file:
        data = json.load(file)

    items = list(data.items())
    total_items = len(items)

    chunk_size = total_items // num_splits
    split_files = []

    for i in range(num_splits):
        start = i * chunk_size
        end = (i + 1) * chunk_size if i < num_splits - 1 else total_items
        split_filename = os.path.join("./", f"temp_part{i}.json")
        for item in items[start:end]:
            write_json(split_filename,{item[0]:item[1]})
        split_files.append(split_filename)

    return split_files


ParallelUTConfig = namedtuple('ParallelUTConfig', ['forward_files', 'backward_files', 'out_path', 'num_splits', 'save_error_data_flag', 'jit_compile_flag', 'device_id', 'csv_file'])


def run_parallel_ut(config):
    processes = []

    def create_cmd(fwd, bwd):
        cmd = [
            'python', 'run_ut.py',
            '-forward', fwd,
            '-backward', bwd,
            '-o', config.out_path,
            '-d' if config.device_id else '',
            str(config.device_id) if config.device_id else '',
            '-j' if config.jit_compile_flag else '',
            '-save_error_data' if config.save_error_data_flag else '',
            '-c' if config.csv_file else '',
            config.csv_file if config.csv_file else ''
        ]
        return [arg for arg in cmd if arg]

    commands = [create_cmd(fwd, config.backward_files[0]) for fwd in config.forward_files]

    for cmd in commands:
        processes.append(subprocess.Popen(cmd))

    for process in processes:
        process.wait()

    for file in config.forward_files:
        os.remove(file)
    try:
        process_csv_and_print_results(config.out_path, config.csv_file)
    except FileNotFoundError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

def process_csv_and_print_results(out_path, csv_file=None):
    csv_files = glob.glob(os.path.join(out_path, 'accuracy_checking_result_*.csv'))
    if not csv_files:
        raise FileNotFoundError("No CSV files found in the specified output path.")
    latest_csv = max(csv_files, key=os.path.getmtime)

    comparator = Comparator(out_path,out_path,False)
    comparator.test_result_cnt = get_statistics_from_result_csv(latest_csv)
    comparator.print_pretest_result()

def main():
    try:
        parser = argparse.ArgumentParser(description='Run UT in parallel')
        parser.add_argument('-forward', '--forward_input_file', required=True, help='The forward input JSON file.')
        parser.add_argument('-backward', '--backward_input_file', required=True, help='The backward input JSON file.')
        parser.add_argument('-o', '--out_path', default="./", help='The UT task result output path.')
        parser.add_argument('-n', '--num_splits', type=int, choices=range(1, 21), default=10, help='Number of splits for parallel processing. Range: 1-8')
        parser.add_argument('-save_error_data', action='store_true', help='Flag to save error data.')
        parser.add_argument('-j', '--jit_compile', action='store_true', help='Flag to turn on jit compile.')
        parser.add_argument('-d', '--device_id', type=int, default=0, help='Device id.')
        parser.add_argument('-c', '--csv_file',type=str, help='CSV file to exclude APIs already tested.')
        args = parser.parse_args()

        check_link(args.forward_input_file)
        check_link(args.backward_input_file)
        forward_file = os.path.realpath(args.forward_input_file)
        backward_file = os.path.realpath(args.backward_input_file)
        check_file_suffix(forward_file, FileCheckConst.JSON_SUFFIX)
        check_file_suffix(backward_file, FileCheckConst.JSON_SUFFIX)
        out_path = os.path.realpath(args.out_path) if args.out_path else "./"
        out_path_checker = FileChecker(out_path, FileCheckConst.DIR, ability=FileCheckConst.WRITE_ABLE)
        out_path = out_path_checker.common_check()
        forward_splits = split_json_file(args.forward_input_file, args.num_splits)
        backward_splits = [backward_file] * args.num_splits

        config = ParallelUTConfig(forward_splits, backward_splits, args.out_path, args.num_splits, args.save_error_data, args.jit_compile, args.device_id, args.csv_file)
        run_parallel_ut(config)
    except KeyboardInterrupt:
        print("Interrupted by user, cleaning up temporary files...")
        for file in glob.glob(f"temp_part*.json"):
            os.remove(file)
        print("Temporary files removed.")
        sys.exit(1)

if __name__ == '__main__':
    main()
