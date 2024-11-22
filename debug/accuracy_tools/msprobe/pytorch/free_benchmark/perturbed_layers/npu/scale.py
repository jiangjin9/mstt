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
#!guo @Rodin
import torch
import torch_npu

from typing import Any, Callable, Dict, List, Optional, Tuple

from msprobe.core.common.const import Const
from msprobe.pytorch.free_benchmark import logger
from msprobe.pytorch.free_benchmark.common.constant import CommonField
from msprobe.pytorch.free_benchmark.common.enums import PerturbationMode
from msprobe.pytorch.free_benchmark.common.params import DataParams
from msprobe.pytorch.free_benchmark.perturbed_layers.npu.npu_base_layser import (
    NpuBaseLayer,
)

class ScaleConst:
    """
    Class for ScaleLayer's const
    """
    SOFTMAX_NAME = "softmax"
    LINEAR_NAME = "linear"
    MATMUL_NAME = "matmul"

    FP16_EPS = torch.finfo(torch.float16).tiny # TODO dtype fix
    FP16_UB = torch.finfo(torch.float16).max
    
    import numpy as np
    SQRT_UB = torch.tensor([np.sqrt(FP16_UB)],dtype=torch.float16).npu()
    
    COMMUNICATION_NAMES = ["all_reduce","all_gather","reduce_scatter"]


class ScaleLayer(NpuBaseLayer):
    var = 1.0
    
    def is_nonvalid(self, tensor_obj):
        if isinstance(tensor_obj, torch.Tensor):
            if not torch.isfinite(tensor_obj).all():
                return True
            return False
        if isinstance(tensor_obj, dict):
            return any(self.is_nonvalid(value) for value in tensor_obj.values())
        if isinstance(tensor_obj, (tuple, list)):
            return any(self.is_nonvalid(value) for value in tensor_obj)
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

    def handle(self, params: DataParams):
        logger.info_on_rank_0(
            f"[msprobe] Free benchmark: Perturbation is "
            f"{PerturbationMode.SCALE} of {self.api_name}.")

        for x in ScaleConst.COMMUNICATION_NAMES:
            if x in self.api_name:
                params.perturbed_result=(params.original_result)/ScaleLayer.var
                ScaleLayer.var = 1.0
                return params.perturbed_result

        if(self.is_nonvalid(params.args)):
            logger.info_on_rank_0(
                f"[msprobe] Free benchmark: INPUT is not valid - Scaling is useless!")
            params.perturbed_result = params.original_result
            return params.perturbed_result
            
        if(ScaleConst.SOFTMAX_NAME in self.api_name):
            new_args = params.args
        else:
            new_args = self.tensor_scale(params.args)

        params.perturbed_result = params.origin_func(*new_args, **params.kwargs)

        if(ScaleConst.SOFTMAX_NAME in self.api_name):
            params.perturbed_result = self.tensor_scale(params.perturbed_result,unscale=True)  
            try:
                new_args1 = params.perturbed_result,*new_args[1:]
                params.perturbed_result = params.origin_func(*new_args1,
                                                            **params.kwargs)
            except KeyError as e:
                logger.info_on_rank_0(
                f"[msprobe] Free benchmark: Something was wrong during softmax recalc!!!")

        return params.perturbed_result
    
            
    def _scale(self, inputs):
        self.scale_factor = (ScaleConst.SQRT_UB 
                             / torch.maximum(ScaleConst.SQRT_UB,
                                             torch.norm(inputs,p=1,dim=-1).max()))
        scaled_inputs = inputs * self.scale_factor
        ScaleLayer.var *= self.scale_factor
        if ScaleLayer.var < ScaleConst.FP16_EPS:
            ScaleLayer.var = ScaleConst.FP16_EPS
        return scaled_inputs
    
    def _unscale(self, output):
        if(ScaleConst.SOFTMAX_NAME in self.api_name):
            unscaled_outputs = (torch.log(output + ScaleConst.FP16_EPS) / ScaleLayer.var).detach()
            ScaleLayer.var = 1.0
            return unscaled_outputs
        