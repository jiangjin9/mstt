import argparse
import ipaddress
import os
import re
import shlex
import shutil
import sys
import logging
from typing import List, Union
from collections import OrderedDict

from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.common.utils import cn_now
from msprof_analyze.prof_common.path_manager import PathManager

logger = logging.getLogger(__name__)


class BaseArgsManager:
    def __init__(self, args):
        self._args = args

    def __repr__(self):
        return str(self.to_dict())

    @property
    def master_addr(self):
        return self._args.master_addr

    @property
    def master_port(self):
        return self._args.master_port

    @property
    def nnodes(self):
        return self._args.nnodes

    @property
    def nproc_per_node(self):
        return self._args.nproc_per_node

    @property
    def node_prof_save_dir(self):
        return self._args.node_prof_save_dir or os.path.join(self.task_output_dir, 'node_prof_save_dir')

    @property
    def master_prof_gather_dir(self):
        return self._args.master_prof_gather_dir or os.path.join(self.task_output_dir, 'master_prof_gather_dir')

    @property
    def output_dir(self):
        return self._args.output_dir

    @property
    def task_name(self):
        if self._args.task_name:
            return self._args.task_name
        return "task_" + cn_now().strftime("%Y%m%d-%H%M%S")

    @property
    def static(self):
        return self._args.static

    @property
    def task_output_dir(self):
        return os.path.join(self.output_dir, self.task_name)

    @property
    def profiling_cmd(self):
        return self._args.profiling_cmd

    @property
    def prof_in_shared_storage(self):
        return getattr(self._args, 'prof_in_shared_storage', False)

    @staticmethod
    def escape_special_chars(text):
        ESCAPE_CHARS_MAP = {
            '\n': '\\n',
            '\t': '\\t',
            '\r': '\\r',
            '\\': '\\\\',
            '\"': '\\\"',
            '\'': '\\\''
        }
        return re.sub(r'([\n\t\r\\\'"])', lambda match: ESCAPE_CHARS_MAP[match.group()], text)

    @staticmethod
    def _check_output_path_valid(output_path: str) -> Union[Exception, None]:
        try:
            if not os.path.exists(output_path):
                PathManager.check_input_directory_path(output_path)
            else:
                PathManager.check_input_directory_path(output_path)
                PathManager.check_path_owner_consistent(output_path)
        except Exception as e:
            return e
        return None

    @staticmethod
    def _check_ip_valid(ip: str) -> Union[Exception, None]:
        try:
            ipaddress.ip_address(ip)
        except ValueError as e:
            return e
        return None

    @staticmethod
    def _check_int_range(
            value: int, min_value: int = Constant.ARG_MIN_INT_VALUE, max_value: int = Constant.ARG_MAX_INT_VALUE
    ) -> Union[Exception, None]:
        if not (min_value <= value <= max_value):
            return ValueError(f"The value must be between {min_value} and {max_value}.")
        return None

    @staticmethod
    def _check_executable_path_valid(executable_path: str) -> Union[Exception, None]:
        try:
            PathManager.check_path_owner_consistent(executable_path)
            if not os.path.isfile(executable_path):
                raise ValueError("The path is not a valid executable file.")
            if not os.access(executable_path, os.X_OK):
                raise ValueError("The file at the path is not executable.")
        except Exception as e:
            return e
        return None

    @staticmethod
    def _check_identifier_valid(identifier: str) -> Union[Exception, None]:
        pattern = r'^[a-zA-Z_][a-zA-Z0-9_-]*$'
        if not re.match(pattern, identifier):
            return ValueError(f"It must start with a letter or underscore, "
                              f"followed by any number of letters, digits, underscores, or dashes.")
        return None

    @staticmethod
    def _check_command_injection(cmd: str) -> Union[Exception, None]:
        dangerous_chars = [';', '&&', '||', '|', '>', '<', '`', '$', '\\']
        for char in dangerous_chars:
            if char in cmd:
                return ValueError(
                    f"Command contains dangerous character '{char}'. "
                    "Command injection is not allowed."
                )
        return None

    @staticmethod
    def _check_dangerous_commands(cmd: str) -> Union[Exception, None]:
        dangerous_commands = [
            'rm', 'mv', 'cp', 'chmod', 'chown', 'dd',
            'mkfs', 'mount', 'umount', 'sudo', 'su',
            'reboot', 'shutdown', 'poweroff', 'init',
            'passwd', 'adduser', 'deluser', 'useradd',
            'userdel', 'groupadd', 'groupdel'
        ]

        cmd_parts = shlex.split(cmd)
        if not cmd_parts:
            return ValueError("Empty command is not allowed")

        base_cmd = os.path.basename(cmd_parts[0])
        if base_cmd in dangerous_commands:
            return ValueError(
                f"Command '{base_cmd}' is not allowed for security reasons"
            )
        return None

    @classmethod
    def safe_format(cls, format_str: str, *args, max_len=Constant.ARG_MAX_LEN):
        """
        Safely formats a string by truncating arguments longer than a specified maximum length and escaping special characters.

        This function is designed to create user-friendly error messages by ensuring that all arguments are displayed in a safe and concise manner.
        It truncates any argument that exceeds the maximum length and appends an ellipsis to indicate the truncation.
        Additionally, it escapes special characters in the arguments to prevent formatting errors or injection issues.

        Args:
            format_str (str): The format string into which the arguments are inserted.
            *args: Variable length argument list to be formatted into the format_str.
            max_len (int): The maximum allowed length of any argument string after which it will be truncated.
                Defaults to Constant.MAX_ARG_LEN.

        Returns:
            str: A formatted string with all arguments safely inserted.
        """

        def _str(x):
            x_str = str(x)
            if len(x_str) > max_len:
                x_str = x_str[:max_len] + "..."
            return cls.escape_special_chars(x_str)

        args = [_str(arg) for arg in args]
        return format_str.format(*args)

    @classmethod
    def raise_error(cls, error_format_msg, *args):
        """
        Raises a RuntimeError with a formatted message that includes special character escaping and length limitation.

        This method is designed to handle untrusted external parameters `*args` by ensuring that the error message is user-friendly.
        It applies special character escaping and truncates arguments to a predefined maximum length to prevent formatting errors or injection issues.

        Args:
            error_format_msg (str): The format string into which the arguments are inserted.
            *args: Variable length argument list to be formatted into the error_format_msg.
        """
        err_msg = cls.safe_format(error_format_msg, *args)
        raise RuntimeError(err_msg)

    def to_dict(self):
        """Automatically convert all properties to a dictionary."""
        properties_dict = {}
        for prop in dir(self):
            if isinstance(getattr(type(self), prop, None), property):
                properties_dict[prop] = getattr(self, prop)
        return properties_dict

    def check_args(self):

        error = self._check_ip_valid(self.master_addr)
        if error:
            self.raise_error('Master address {} is not valid: {}', self.master_addr, error)

        error = self._check_int_range(self.master_port,
                                      min_value=Constant.ARG_MIN_PORT_VALUE, max_value=Constant.ARG_MAX_PORT_VALUE)
        if error:
            self.raise_error('Master port {} is not valid: {}', self.master_port, error)

        error = self._check_int_range(self.nnodes, min_value=1)
        if error:
            self.raise_error('Total number of nodes {} is not valid: {}', self.nnodes, error)

        error = self._check_int_range(self.nproc_per_node, min_value=1)
        if error:
            self.raise_error('Number of processes per node {} is not valid: {}', self.nproc_per_node, error)

        error = self._check_output_path_valid(self.output_dir)
        if error:
            self.raise_error('Output directory {} is not valid: {}', self.output_dir, error)

        error = self._check_identifier_valid(self.task_name)
        if error:
            self.raise_error('Task name {} is not valid: {}', self.task_name, error)

        error = self._check_output_path_valid(self.node_prof_save_dir)
        if error:
            self.raise_error('Node prof save directory {} is not valid: {}', self.node_prof_save_dir, error)

        error = self._check_output_path_valid(self.master_prof_gather_dir)
        if error:
            self.raise_error('Master prof gather directory {} is not valid: {}', self.master_prof_gather_dir, error)

        self._check_profiling_cmd_valid(self.profiling_cmd)

    def _check_profiling_cmd_valid(self, profiling_cmd: str) -> None:
        if not profiling_cmd.strip():
            logger.error('Profiling command should not be empty.')

        if profiling_cmd in Constant.DEFAULT_PROFILING_COMMANDS:
            logger.info(self.safe_format('Using default profiling command for {}', profiling_cmd))
            return

        if len(self.profiling_cmd) > Constant.ARG_MAX_LEN:
            self.raise_error(
                'The profiling command is too long, it must be less than {} characters', Constant.ARG_MAX_LEN)

        error = self._check_command_injection(self.profiling_cmd)
        if error:
            self.raise_error('Profiling command {} is not valid: {}', self.profiling_cmd, error)

        error = self._check_dangerous_commands(self.profiling_cmd)
        if error:
            self.raise_error('Profiling command {} is not valid: {}', self.profiling_cmd, error)


class PrecheckArgsManager(BaseArgsManager):
    def __init__(self, args):
        super().__init__(args)

        self._args = args
        self._ssh_remote_hosts = {}
        self._host_ips = []

        self.check_args()

    @property
    def host_ips(self):
        return self._host_ips

    @property
    def host_config_file(self):
        return self._args.host_config_file

    @property
    def ssh_remote_hosts(self):
        return self._ssh_remote_hosts

    @property
    def python_path(self):
        if not self._args.python_path:
            return sys.executable

        if os.path.exists(self._args.python_path):
            return self._args.python_path

        python_path = shutil.which(self._args.python_path)
        return python_path

    @classmethod
    def _check_host_ips_valid(cls, host_ips: List[str]) -> Union[Exception, None]:
        if not host_ips:
            return None

        for i, ip in enumerate(host_ips):
            if not ipaddress.ip_address(ip):
                return ValueError(f"The {i}-th host ip is not valid.")

        if len(host_ips) != len(set(host_ips)):
            return ValueError("Host IPs must be unique.")

        return None

    def try_to_parse_host_config_file(self, host_config_file: str) -> Union[Exception, OrderedDict]:
        if not host_config_file:
            logger.info("SSH config file is not provided.")
            logger.info("Use default ssh settings for all nodes: ssh_key_file, user, port = ~/.ssh/id_rsa, $USER, 22")
            return {}

        if not os.path.isfile(host_config_file):
            return FileNotFoundError(f"SSH config file {host_config_file} does not exist.")

        PathManager.check_path_readable(host_config_file)
        PathManager.check_file_size(host_config_file)

        ssh_remote_hosts = []
        required_fields = ['host_ip', 'ssh_key_file', 'user', 'port']
        with open(host_config_file, 'r') as f:
            header = f.readline().strip().split(',')
            if any(field not in header for field in required_fields):
                return ValueError(f"Host config file {host_config_file} is missing required fields: {required_fields}")

            for line in f:
                values = line.strip().split(',')
                if len(values) != len(required_fields):
                    return ValueError(
                        f"Host config file {host_config_file} has invalid number of fields in line: {line}")

                host_ip, ssh_key_file, user, port = values
                ssh_key_file = PathManager.expanduser_for_argumentparser(ssh_key_file)
                port = int(port)

                exception = None
                try:
                    PathManager.check_path_readable(ssh_key_file)
                    if os.stat(ssh_key_file).st_mode & 0o777 != 0o600:
                        raise ValueError(f"SSH key file {ssh_key_file} must have permissions set to 600")

                    exception = self._check_int_range(port, min_value=Constant.ARG_MIN_PORT_VALUE,
                                                      max_value=Constant.ARG_MAX_PORT_VALUE) \
                                or self._check_identifier_valid(user) \
                                or self._check_ip_valid(host_ip)

                except Exception as e:
                    exception = e

                if exception:
                    return RuntimeError(
                        f"Host config file {host_config_file} is not valid, invalid line: {line}, error: {exception}")

                ssh_remote_hosts.append({
                    'host': host_ip,
                    'username': user,
                    'key_filename': ssh_key_file,
                    'port': int(port)
                })

        ssh_remote_hosts = OrderedDict({item['host']: item for item in ssh_remote_hosts})
        return ssh_remote_hosts

    def check_args(self):
        super().check_args()

        error = self._check_executable_path_valid(self.python_path)
        if error:
            self.raise_error('Python path {} is not valid: {}', self.python_path, error)

        # Ensure either host_ips or host_config_file is provided
        if not self.host_config_file and not self._args.host_ips:
            self.raise_error('Either host config file or host ips must be provided')

        # If host_ips is provided, validate it first
        if self._args.host_ips:
            error = self._check_host_ips_valid(self._args.host_ips)
            if error:
                self.raise_error('Host ips {} is not valid: {}', self._args.host_ips, error)

            # Set the validated host_ips
            self._host_ips = self._args.host_ips

        # If config file is provided, parse and validate it
        if self.host_config_file:
            res = self.try_to_parse_host_config_file(self.host_config_file)
            if isinstance(res, Exception):
                self.raise_error('Host config file {} is not valid: {}', self.host_config_file, res)
            self._ssh_remote_hosts = res
            config_file_ips = list(self._ssh_remote_hosts.keys())

            # If host_ips is also provided, verify they match
            if self._args.host_ips:
                if not set(self._args.host_ips) == set(config_file_ips):
                    self.raise_error('Host ips does not match the IPs in host config file. Given: {}, In file: {}',
                                     self._args.host_ips, config_file_ips)
            else:
                # If only config file is provided, use IPs from the config file
                self._host_ips = config_file_ips

        # Validate number of nodes and master node configuration
        if self.nnodes != len(self.host_ips):
            self.raise_error(
                'The number of nodes {} is not equal to the number of host ips {}',
                self.nnodes, len(self.host_ips))

        if self.master_addr != self.host_ips[0]:
            self.raise_error(
                'The master address {} is not the first host ip {}',
                self.master_addr, self.host_ips[0])


class PrecheckRunnerArgsManager(BaseArgsManager):
    def __init__(self, args):
        super().__init__(args)

        self._args = args
        self.check_args()

    @property
    def node_rank(self):
        return self._args.node_rank

    def check_args(self):
        super().check_args()

        error = self._check_int_range(self.node_rank, min_value=0, max_value=self.nnodes - 1)
        if error:
            self.raise_error('Node rank {} is not valid: {}', self.node_rank, error)
