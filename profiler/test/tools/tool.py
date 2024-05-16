import os
import re
import shutil
import shlex
from subprocess import Popen, PIPE


def delete_file(pattern, work_path):
    file_list = os.listdir(work_path)
    for file_name in file_list:
        if re.match(pattern, file_name):

            os.remove(os.path.join(work_path, file_name))


def recover_env(work_path="./"):
    if os.path.exists("./log"):
        shutil.rmtree("./log")

    if os.path.exists("./tune_ops_file.cfg"):
        os.remove("./tune_ops_file.cfg")

    delete_file(r"att_advisor_+", work_path)


def run_command(cmd):
    # Make sure the process output can be displayed on the console
    p = Popen(shlex.split(cmd, posix=False), stdout=PIPE, bufsize=0, universal_newlines=False)
    p.wait()


def init_env():
    test_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../", "data",
                                            "asight-0.3.52.dev0+ge3f3b41.d20231111-py3-none-any.whl"))
    try:
        import asight
    except Exception:
        run_command(f"pip install {test_dir}")
