#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import hashlib
import os
import time
from typing import Any
import numpy as np
import torch
from loguru import logger
from matplotlib import pyplot as plt
from cc_debugger.common.utils import Tools
from cc_debugger.core.config import config
from cc_debugger.core.const import FigConfig
from cc_debugger.models.models import HandlerParams


class RelativeHandler:
    """
    对相对误差进行处理

    """

    def __init__(self, func_id):
        self.func_id = func_id

    # 开始绘制
    @staticmethod
    def err_dist_hist(original_result, fuzz_result, dtype, func_id):
        plt.clf()
        # 计算Output Error Distrubution, Reshape to Dim=1
        m = torch.zeros_like(original_result)
        scale = FigConfig.DTYPE_SCALE_THD.get(dtype)
        res = torch.where(fuzz_result > FigConfig.LOWER_BOUND,
                          torch.div(original_result - fuzz_result, original_result) * scale, m).reshape(-1)
        # 直方图上下界,分隔的段数,Y轴类型
        bound_max = FigConfig.MAX
        if FigConfig.ABS_MODE:
            res = torch.abs(res)
            bound_min = 0
        else:
            bound_min = - bound_max
        cnt = FigConfig.CNT * (bound_max - bound_min)
        if FigConfig.Y_LOG:
            plt.yscale('log')
        sort = torch.histc(res, cnt, bound_min, bound_max).cpu()
        plt.plot(np.linspace(bound_min, bound_max, cnt), sort)

        # 保存位置save_root/func_name/func_id.png
        plt.xlabel("Rel-Error * " + str(scale))
        plt.ylabel("Count")
        file_name = f"{str(original_result)}_{time.time()}"
        file_name = hashlib.sha1(file_name.encode('utf-8')).hexdigest() + '.png'
        file_path = config.fig_dir.joinpath(str(dtype))
        fig_path = file_path.joinpath(func_id).joinpath(file_name)
        os.makedirs(fig_path.parent, exist_ok=True)
        plt.savefig(fig_path)

    def handle(self, params: HandlerParams) -> Any:
        """
        :param params: cc_debugger.models.models.HandlerParams类
        :return:
        """
        # 计算出当前api的2个ratio，y1：y2
        ans1 = params.func_result.result_original
        ans2 = params.func_result.result_fuzzed
        try:
            # check_handle只针对浮点型
            input_dtype = Tools.get_first_tensor(params.args).dtype
            if isinstance(ans1, (list, tuple)):
                self.err_dist_hist(ans1[0], ans2[0].to(ans1[0].dtype), input_dtype, params.func_id)
            elif isinstance(ans1, torch.Tensor):
                self.err_dist_hist(ans1, ans2.to(ans1.dtype), input_dtype, params.func_id)
        except Exception as e:
            logger.error(e)
            return params.func_result.result_original
        logger.debug('[{}] relative layer finished.', self.func_id)
        # 和已知的范数进行比较 得到当前的最大值
        return params.func_result.result_original
