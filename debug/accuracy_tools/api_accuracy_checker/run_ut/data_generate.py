#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2023-2023. Huawei Technologies Co., Ltd. All rights reserved.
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
"""

import os
from functools import reduce
import torch
import numpy
from sklearn.mixture import GaussianMixture

from api_accuracy_checker.common.utils import Const, check_file_or_directory_path, check_object_type, print_warn_log, \
    print_error_log, get_full_data_path, CompareException

TORCH_TYPE = ["torch.device", "torch.dtype"]
TENSOR_DATA_LIST = ["torch.Tensor", "torch.nn.parameter.Parameter"]
FLOAT_TYPE = ['torch.float32', 'torch.float', 'torch.float64', 'torch.double', 'torch.float16',
              'torch.half', 'torch.bfloat16']
NUMPY_TYPE = ["numpy.int8", "numpy.int16", "numpy.int32", "numpy.int64", "numpy.uint8", "numpy.uint16", "numpy.uint32",
              "numpy.uint64", "numpy.float16", "numpy.float32", "numpy.float64", "numpy.float128", "numpy.complex64", 
              "numpy.complex128", "numpy.complex256", "numpy.bool_", "numpy.string_", "numpy.bytes_", "numpy.unicode_"]

# 混合高斯分布的参数
MIXTURE_NUM = 60
MEANS = [[-0.90630046], [0.3976146], [-8.12202817], [2.41512428], [7.68169974], [-0.11817227],
         [-2.24986856], [1.38610282], [0.91870495], [-1.3920675], [-0.4314244], [-4.57607065],
         [10.85386449], [4.95477003], [0.08102847], [-10.33288383], [3.15853357], [1.83133094],
         [0.67944653], [-0.64544509], [-6.50115107], [-3.36336446], [-1.77839844], [0.15470124],
         [-1.05384388], [6.54663049], [1.21065337], [9.74396912], [0.57836623], [-9.59883736],
         [-0.26750744], [-0.04772553], [3.6991399], [-2.00813793], [1.58605376], [2.11007107],
         [-5.57768308], [0.2310031], [-3.8617996], [2.76919725], [0.01421921], [12.09310097],
         [-0.53282307], [-2.57123552], [-0.76824228], [8.61746801], [0.79380533], [-2.96120474],
         [1.05258435], [0.31190754], [-8.98157273], [-1.21733214], [-1.56534991], [4.28445562],
         [-0.19115578], [-0.34731033], [-7.34397863], [6.91834518], [5.89964413], [0.48468799]]
COVARIANCES = [[[0.00302839]], [[0.00108453]], [[0.06761638]], [[0.01495256]], [[0.06300568]], [[0.00075323]],
               [[0.01246062]], [[0.00557619]], [[0.00251066]], [[0.00485014]], [[0.00128259]], [[0.0900816]],
               [[0.12750688]], [[0.08472858]], [[0.00074744]], [[0.10663907]], [[0.02802907]], [[0.00999912]],
               [[0.00167944]], [[0.00218833]], [[0.05734891]], [[0.03750759]], [[0.00697134]], [[0.00089667]],
               [[0.00366131]], [[0.02727049]], [[0.00444373]], [[0.12938543]], [[0.00138003]], [[0.06422215]],
               [[0.00091232]], [[0.00065234]], [[0.03280575]], [[0.00821412]], [[0.00735882]], [[0.011481]],
               [[0.09301489]], [[0.00101029]], [[0.0502939]], [[0.02221458]], [[0.00063465]], [[0.08230736]],
               [[0.00163939]], [[0.01690129]], [[0.00266118]], [[0.09646151]], [[0.00220726]], [[0.02225658]],
               [[0.0033048]], [[0.00103303]], [[0.06393389]], [[0.00431035]], [[0.00589802]], [[0.04177725]],
               [[0.0008337]], [[0.00106728]], [[0.08086239]], [[0.01999088]], [[0.04532048]], [[0.0012014]]]
WEIGHTS = [0.02353402, 0.03350083, 0.00084053, 0.00344171, 0.00038994, 0.05511965,
           0.00420134, 0.0137551, 0.02090446, 0.01232139, 0.03476625, 0.00069373,
           0.00038761, 0.0007065, 0.06325675, 0.00034156, 0.00162409, 0.00892773,
           0.02694252, 0.03208718, 0.00037551, 0.0015029, 0.00741918, 0.05311522,
           0.01991711, 0.00028697, 0.01630177, 0.00045119, 0.02822331, 0.00079747,
           0.04034301, 0.06423675, 0.00127726, 0.00544027, 0.01103413, 0.00605472,
           0.00058945, 0.04388535, 0.00154465, 0.00251271, 0.07021151, 0.00014318,
           0.03357945, 0.00340797, 0.02669867, 0.00050869, 0.02300965, 0.00234194,
           0.01851073, 0.03895449, 0.00063808, 0.01621493, 0.00953518, 0.0007524,
           0.04538634, 0.03444738, 0.00047165, 0.00025994, 0.00040742, 0.03146858]
GMM = None


def gen_data(info, need_grad, convert_type, real_data_path=None):
    """
    Function Description:
        Based on arg basic information, generate arg data
    Parameter:
        info: arg basic information. Dict
        need_grad: set Tensor grad for backward
        convert_type: convert ori_type to dist_type flag.
    """
    check_object_type(info, dict)
    data_type = info.get('type')
    data_path = info.get('datapath')
    data_path = get_full_data_path(data_path, real_data_path)
    if data_type in TENSOR_DATA_LIST:
        if data_path:
            data = gen_real_tensor(data_path, convert_type)
        else:
            data = gen_random_tensor(info, convert_type)
        if info.get('requires_grad') and need_grad:
            data.requires_grad_(True)
            temp_data = data * 1
            data = temp_data.type_as(data)
            data.retain_grad()
    elif data_type.startswith("numpy"):
        if data_type not in NUMPY_TYPE:
            raise Exception("{} is not supported now".format(data_type))
        data = info.get("value")
        try:
            data = eval(data_type)(data)
        except Exception as err:
            print_error_log("Failed to convert the type to numpy: %s" % str(err))
    else:
        data = info.get('value')
        if info.get("type") == "slice":
            data = slice(*data)
    return data


def gen_real_tensor(data_path, convert_type):
    """
    Function Description:
        Based on API data path, generate input parameters real data
    Parameter:
        data_path: API data path
        convert_type: convert ori_type to dist_type flag.
    """
    data_path = os.path.realpath(data_path)
    check_file_or_directory_path(data_path)
    if not data_path.endswith('.pt') and not data_path.endswith('.npy'):
        error_info = f"The file: {data_path} is not a pt or numpy file."
        raise CompareException(CompareException.INVALID_FILE_ERROR, error_info)
    if data_path.endswith('.pt'):
        data = torch.load(data_path)
    else:
        data_np = numpy.load(data_path)
        data = torch.from_numpy(data_np)
    if convert_type:
        ori_dtype = Const.CONVERT.get(convert_type)[0]
        dist_dtype = Const.CONVERT.get(convert_type)[1]
        if str(data.dtype) == ori_dtype:
            data = data.type(eval(dist_dtype))
    return data


def gen_random_tensor(info, convert_type):
    """
    Function Description:
        Based on API MAX and MIN, generate input parameters random data
    Parameter:
        info: API data info
        convert_type: convert ori_type to dist_type flag.
    """
    check_object_type(info, dict)
    low, high = info.get('Min'), info.get('Max')
    data_dtype = info.get('dtype')
    shape = tuple(info.get('shape'))
    if not isinstance(low, (int, float)) or not isinstance(high, (int, float)):
        error_info = f'Data info Min: {low} , Max: {high}, info type must be int or float.'
        raise CompareException(CompareException.INVALID_PARAM_ERROR, error_info)
    if data_dtype == "torch.bool":
        data = gen_bool_tensor(low, high, shape)
    else:
        data = gen_common_tensor(low, high, shape, data_dtype, convert_type)
    return data


def gmm_tensor(low, high, shape, data_dtype):
    global GMM
    if GMM is None:
        GMM = GaussianMixture(n_components=MIXTURE_NUM, random_state=0)
        GMM.means_ = numpy.array(MEANS)
        GMM.covariances_ = numpy.array(COVARIANCES)
        GMM.weights_ = numpy.array(WEIGHTS)
        GMM.covariance_type = "full"
        GMM.coverged_ = True
    element_nums = reduce(lambda x, y: x * y, shape)
    datas, _ = GMM.sample(element_nums) # 生成的数据和label
    return torch.tensor(datas, dtype=eval(data_dtype)).clamp(low, high)


def gen_common_tensor(low, high, shape, data_dtype, convert_type):
    """
    Function Description:
        Based on API basic information, generate int or float tensor
    Parameter:
        low: The minimum value in Tensor
        high: The max value in Tensor
        shape:The shape of Tensor
        data_dtype: The data type of Tensor
        convert_type: convert ori_type to dist_type flag.
    """
    if convert_type:
        ori_dtype = Const.CONVERT.get(convert_type)[0]
        if ori_dtype == data_dtype:
            data_dtype = Const.CONVERT.get(convert_type)[1]
    if data_dtype in FLOAT_TYPE:
        if high in [float('inf'), float('-inf')] or low in [float('inf'), float('-inf')]:
            error_info = 'Parameter contains inf, skip comparison.'
            raise CompareException(CompareException.INVALID_PARAM_ERROR, error_info)
        tensor = gmm_tensor(low, high, shape, data_dtype)
    elif 'int' in data_dtype or 'long' in data_dtype:
        low, high = int(low), int(high)
        tensor = torch.randint(low, high + 1, shape, dtype=eval(data_dtype))
    else:
        print_error_log('Dtype is not supported: ' + data_dtype)
        raise NotImplementedError()
    if tensor.nelement() == 0:
        return tensor
    tmp_tensor = tensor.reshape(-1)
    tmp_tensor[0] = low
    tmp_tensor[-1] = high
    data = tmp_tensor.reshape(shape)
    return data


def gen_bool_tensor(low, high, shape):
    """
    Function Description:
        Based on API basic information, generate bool tensor
    Parameter:
        low: The minimum value in Tensor
        high: The max value in Tensor
        shape:The shape of Tensor
    """
    low, high = int(low), int(high)
    if low > high:
        low, high = high, low
    tensor = torch.randint(low, high + 1, shape)
    data = torch.gt(tensor, 0)
    return data


def gen_args(args_info, need_grad=True, convert_type=None, real_data_path=None):
    """
    Function Description:
        Based on API basic information, generate input parameters: args, for API forward running
    Parameter:
        api_info: API basic information. List
        need_grad: set Tensor grad for backward
        convert_type: convert ori_type to dist_type flag.
        real_data_path: the root directory for storing real data.
    """
    check_object_type(args_info, list)
    args_result = []
    for arg in args_info:
        if isinstance(arg, (list, tuple)):
            data = gen_args(arg, need_grad, convert_type, real_data_path)
        elif isinstance(arg, dict):
            data = gen_data(arg, need_grad, convert_type, real_data_path)
        else:
            print_warn_log(f'Warning: {arg} is not supported')
            raise NotImplementedError()
        args_result.append(data)
    return args_result


def gen_kwargs(api_info, convert_type=None, real_data_path=None):
    """
    Function Description:
        Based on API basic information, generate input parameters: kwargs, for API forward running
    Parameter:
        api_info: API basic information. Dict
        convert_type: convert ori_type to dist_type flag.
        real_data_path: the root directory for storing real data.
    """
    check_object_type(api_info, dict)
    kwargs_params = api_info.get("kwargs")
    for key, value in kwargs_params.items():
        if isinstance(value, (list, tuple)):
            kwargs_params[key] = gen_list_kwargs(value, convert_type, real_data_path)
        elif value.get('type') in TENSOR_DATA_LIST or value.get('type').startswith("numpy"):
            kwargs_params[key] = gen_data(value, True, convert_type, real_data_path)
        elif value.get('type') in TORCH_TYPE:
            gen_torch_kwargs(kwargs_params, key, value)
        else:
            kwargs_params[key] = value.get('value')
    return kwargs_params


def gen_torch_kwargs(kwargs_params, key, value):
    if value.get('type') != "torch.device":
        kwargs_params[key] = eval(value.get('value'))


def gen_list_kwargs(kwargs_item_value, convert_type, real_data_path=None):
    """
    Function Description:
        When kwargs value is list, generate the list of kwargs result
    Parameter:
        kwargs_item_value: kwargs value before to generate. List
        convert_type: convert ori_type to dist_type flag.
    """
    kwargs_item_result = []
    for item in kwargs_item_value:
        if item.get('type') in TENSOR_DATA_LIST:
            item_value = gen_data(item, False, convert_type, real_data_path)
        else:
            item_value = item.get('value')
        kwargs_item_result.append(item_value)
    return kwargs_item_result


def gen_api_params(api_info, need_grad=True, convert_type=None, real_data_path=None):
    """
    Function Description:
        Based on API basic information, generate input parameters: args, kwargs, for API forward running
    Parameter:
        api_info: API basic information. Dict
        need_grad: set grad for backward
        convert_type: convert ori_type to dist_type flag.
    """
    check_object_type(api_info, dict)
    if convert_type and convert_type not in Const.CONVERT:
        error_info = f"convert_type params not support {convert_type}."
        raise CompareException(CompareException.INVALID_PARAM_ERROR, error_info)
    kwargs_params = gen_kwargs(api_info, convert_type, real_data_path)
    if api_info.get("args"):
        args_params = gen_args(api_info.get("args"), need_grad, convert_type, real_data_path)
    else:
        print_warn_log(f'Warning: No args in {api_info} ')
        args_params = []
    return args_params, kwargs_params
