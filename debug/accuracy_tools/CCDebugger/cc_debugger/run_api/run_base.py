# !/usr/bin/python3.7
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import pickle
from dataclasses import dataclass
from io import BytesIO
from typing import IO, Any
from urllib.parse import urljoin

import requests
import torch
from cc_debugger.core.config import base_settings, device_settings
from cc_debugger.core.enums import CCDMode
from cc_debugger.run_api.run_case import RunCaseFactory

try:
    import torch_npu
except ImportError:
    pass


@dataclass
class UploadData:
    api_name: str
    test_mode: str


@dataclass
class InputAndOutputFiles:
    up_input_file: IO[Any]
    up_output_file: IO[Any]

    def to_dict(self):
        return {
            'up_input_file': self.up_input_file,
            'up_output_file': self.up_output_file
        }


class BaseRun:
    def __init__(self, api_name, data: dict, device):
        self.api_name = api_name
        self.data = data
        self.device = device

    def convert_tensor_dtype(self, tensor_seq, origin_dtype: torch.dtype, target_dtype: torch.dtype):
        """
        cpu can't deal with fp16, but can deal with bf16
        If the dtype of the tensor is float16, it is changed to float32
        :return:
        """
        if isinstance(tensor_seq, torch.Tensor) and tensor_seq.dtype == origin_dtype:
            return tensor_seq.to(target_dtype)
        if isinstance(tensor_seq, dict):
            return {k: self.convert_tensor_dtype(v, origin_dtype, target_dtype) for k, v in tensor_seq.items()}
        if isinstance(tensor_seq, (tuple, list)):
            return type(tensor_seq)([self.convert_tensor_dtype(v, origin_dtype, target_dtype) for v in tensor_seq])
        return tensor_seq

    def run(self):
        run_case = RunCaseFactory.create_run_case()
        rc = run_case(self.api_name, self.data, self.device)
        return rc.run_on_device()

    def cpu_run(self):
        """
        use the same input data with npu, but convert fp16->fp32 for cpu can not calculate fp16
        :return:
        """
        input_data = self.convert_tensor_dtype(self.data, torch.float16, torch.float32)
        run_case = RunCaseFactory.create_run_case()
        rc = run_case(self.api_name, input_data, CCDMode.CPU.value)
        res = rc.run_on_device()
        return res


class RemoteRun:

    @staticmethod
    def run_remote_result(name, req_data, api_url):
        """
        get the remote server run result
        :param name:
        :param req_data:
        :param api_url:
        :return:
        """
        _server_url = urljoin(device_settings.get(CCDMode.GPU).server_url, api_url)
        with BytesIO(pickle.dumps(req_data, protocol=4)) as fb:
            r: requests.Response = requests.post(url=_server_url, data={"api_name": name,
                                                                        "test_mode": base_settings.mode.value},
                                                 files={"up_input_file": ("input.pickle", fb)})
        if r.status_code == 200:
            return pickle.loads(r.content)
        raise ValueError(f"Failed GPU RUN {name}")
