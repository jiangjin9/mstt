# # Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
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

import torch
import torch_npu
import numpy as np

from typing import Any, Callable, Dict, List, Optional, Tuple

from msprobe.pytorch.free_benchmark.perturbed_layers.npu.npu_base_layser import NpuBaseLayer
from msprobe.pytorch.free_benchmark.common.utils import Tools
from msprobe.pytorch.free_benchmark.common.enums import DeviceType
from msprobe.core.common.const import Const
from msprobe.pytorch.free_benchmark import logger
from msprobe.pytorch.free_benchmark.common.constant import CommonField
from msprobe.pytorch.free_benchmark.common.enums import PerturbationMode
from msprobe.pytorch.free_benchmark.common.params import DataParams

class ScaleConst:
    """
    Class for ScaleLayer's const
    """
    SOFTMAX_NAME = "softmax"
    LINEAR_NAME = "linear"
    MATMUL_NAME = "matmul"
    BMM_NAME = "bmm"

    FP16_EPS = torch.finfo(torch.float16).tiny # TODO dtype fix
    FP16_UB = torch.finfo(torch.float16).max
    

    SQRT_UB = torch.tensor([np.sqrt(FP16_UB)], dtype=torch.float16).npu()
    SQRT_UB_INV = torch.tensor([1 / np.sqrt(FP16_UB)], dtype=torch.float16).npu()
    
    COMMUNICATION_NAMES = ["all_reduce","all_gather","reduce_scatter"]
    
class AutoLayer(NpuBaseLayer):
    def check_catastrophe(self, tensor_obj):
        if isinstance(tensor_obj, torch.Tensor):
            if torch.all(tensor_obj.eq(0)):
                return True
            if torch.isinf(tensor_obj).any():
                return True
            if torch.isnan(tensor_obj).any():
                return True
            return False
        if isinstance(tensor_obj, dict):
            return any(self.check_catastrophe(value) for value in tensor_obj.values())
        if isinstance(tensor_obj, (tuple, list)):
            return any(self.check_catastrophe(value) for value in tensor_obj)
        return False

    def tensor_scale(self, tensor_obj,unscale=False):
        if isinstance(tensor_obj, torch.Tensor):
            if(unscale):
                tensor_obj = self._unscale(tensor_obj)
            else:
                tensor_obj = self._scale(tensor_obj)
                self.is_added = True
            return tensor_obj
        if isinstance(tensor_obj, dict):
            return {
                key: self.tensor_scale(value) 
                for key, value in tensor_obj.items()
            }
        if isinstance(tensor_obj, (tuple, list)):
            return type(tensor_obj)(
                [self.tensor_scale(value) for value in tensor_obj]
            )
        return tensor_obj
    
    def tensor_contiguous(self, tensor_obj):
        if isinstance(tensor_obj, torch.Tensor):
            return tensor_obj.contiguous()
        if isinstance(tensor_obj, dict):
            return {
                key: self.tensor_contiguous(value) 
                for key, value in tensor_obj.items()
            }
        if isinstance(tensor_obj, (tuple, list)):
            return type(tensor_obj)(
                [self.tensor_contiguous(value) for value in tensor_obj]
            )
        return tensor_obj 
    
    def improve_tensor_precision(self, tensor_obj):
        if (
            isinstance(tensor_obj, torch.Tensor)
            and torch.is_floating_point(tensor_obj)
            and tensor_obj.dtype not in [torch.float32, torch.float64]
        ):
            self._set_improve_values(tensor_obj)
            tensor_obj = self._change_dtype(tensor_obj)
            self.is_added = True
            return tensor_obj
        if isinstance(tensor_obj, dict):
            return {
                key: self.improve_tensor_precision(value)
                for key, value in tensor_obj.items()
            }
        if isinstance(tensor_obj, (tuple, list)):
            return type(tensor_obj)(
                [self.improve_tensor_precision(value) for value in tensor_obj]
            )
        return tensor_obj
    
    def handle(self, params: DataParams):
        is_scale_applicable = (
            ScaleConst.SOFTMAX_NAME in self.api_name or
            ScaleConst.LINEAR_NAME in self.api_name or
            ScaleConst.MATMUL_NAME in self.api_name or
            ScaleConst.BMM_NAME in self.api_name
        )
        
        self.scale_factor = 1.0
        params.perturbed_result = params.original_result
        if not self.check_catastrophe(params.perturbed_result):
            return params.perturbed_result
        logger.info_on_rank_0(
                f"[msprobe] Free benchmark: An Problem shows here. "
            )
        
        #! Try Scale
        if is_scale_applicable:
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: Perturbation is "
                f"{PerturbationMode.AUTO} of {self.api_name}. "
                f"Trying Scale for this."
            )
            new_args = self.tensor_scale(params.args)
            params.perturbed_result = params.origin_func(
                *new_args, **params.kwargs)
    
            if (ScaleConst.SOFTMAX_NAME in self.api_name):
                params.perturbed_result = self.tensor_scale(
                    params.perturbed_result, unscale=True)
                try:
                    new_args1 = params.perturbed_result, *new_args[1:]
                    params.perturbed_result = params.origin_func(*new_args1,
                                                                **params.kwargs)
                except KeyError as e:
                    logger.info_on_rank_0(
                        f"[msprobe] Free benchmark: Something was wrong during softmax recalc!!!")
            else:
                params.perturbed_result = self.tensor_scale(
                    params.perturbed_result, unscale=True)
        
            if not self.check_catastrophe(params.perturbed_result):
                logger.info_on_rank_0(
                    f"[msprobe] Free benchmark: Autofix-'Scaler' is Useful, "
                    f"Problem solved."
                )
                return params.perturbed_result
        
        #! Try improve precision
        if self.check_catastrophe(params.perturbed_result):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: 'Scaler' is Useless. "
                f"Trying 'improve precision' for "
                f"{PerturbationMode.AUTO} of {self.api_name}."
            )
            new_args = self.improve_tensor_precision(params.args)
            if params.fuzz_stage == Const.BACKWARD:
                new_kwargs = {}
            else:
                new_kwargs = self.improve_tensor_precision(params.kwargs)
            if "inplace" in new_kwargs:
                new_kwargs["inplace"] = False
            params.perturbed_result = params.origin_func(*new_args, **new_kwargs)
        
        if not self.check_catastrophe(params.perturbed_result):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: Autofix-'Improve Precision' is Useful, "
                f"Problem solved."
            )
            return params.perturbed_result
        
        #! Try Synchronize
        if self.check_catastrophe(params.perturbed_result):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: 'Improve Precision' is Useless "
                f"Trying 'Synchronize' for "
                f"{PerturbationMode.AUTO} of {self.api_name}."
            )
            torch_npu.npu.synchronize()
            params.perturbed_result = params.origin_func(*params.args, **params.kwargs)
            torch_npu.npu.synchronize()
            
        if not self.check_catastrophe(params.perturbed_result):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: Autofix-'Synchronize' is Useful, "
                f"Problem solved."
            )
            return params.perturbed_result
        
        #! Try Contiguous
        if self.check_catastrophe(params.perturbed_result):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: 'Synchronize' is Useless, too. "
                f"Trying 'Contiguous' for"
                f"{PerturbationMode.AUTO} of {self.api_name}."
            )
            new_args = self.tensor_contiguous(params.args)
            new_kwargs = self.tensor_contiguous(params.kwargs)
            params.perturbed_result = params.origin_func(*new_args, **new_kwargs)
        
        if not self.check_catastrophe(params.perturbed_result):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: Autofix-'Contiguous' is Useful, "
                f"Problem solved."
            )
            return params.perturbed_result
        
        #! Hint to 'tocpu'
        if self.check_catastrophe(params.perturbed_result):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: 'Contiguous' is Useless, too. "
                f"Please set pert_mode to 'To_cpu' for further check."
            )
        return params.original_result
   
    def _get_scale_factor(self, inputs):
        nominator = ScaleConst.SQRT_UB
        x_norm = torch.norm(inputs, p=1, dim=-1).max()
        if(torch.isfinite(x_norm).all()):
            denominator = torch.maximum(ScaleConst.SQRT_UB, x_norm)
        else:
            # if L1 norm of inputs is inf scale to 1 / sqrt(FP16_UB)
            return ScaleConst.SQRT_UB_INV.to(torch.get_device(inputs))
        computed_scale = (nominator / denominator).to(torch.get_device(inputs))
        return computed_scale
    
    def _scale(self, inputs):
        cur_scale = self._get_scale_factor(inputs)
        self.scale_factor = max(ScaleConst.FP16_EPS,
                                cur_scale * self.scale_factor)
        scaled_inputs = inputs * cur_scale
        return scaled_inputs
 
    def _unscale(self, output):
        if (ScaleConst.SOFTMAX_NAME in self.api_name):
            unscaled_outputs = (torch.log(output + ScaleConst.FP16_EPS) / self.scale_factor)
            return unscaled_outputs
        else:
            rescale_factor = max(self.scale_factor, (torch.max(output)) / ScaleConst.SQRT_UB)
            unscaled_outputs = output / rescale_factor
            return unscaled_outputs
    
    def _set_improve_values(self, inputs):
        if inputs.dtype in [torch.float16, torch.bfloat16]:
            self.perturbed_value = torch.float32

    def _change_dtype(self, inputs):
        if hasattr(inputs, CommonField.DEVICE):
            device = inputs.device
            if device is CommonField.META:
                new_inputs = inputs.to(
                    device=CommonField.META, dtype=self.perturbed_value
                )
            else:
                new_inputs = inputs.to(dtype=self.perturbed_value).to(device)
        else:
            new_inputs = inputs.to(dtype=self.perturbed_value)
        return new_inputs