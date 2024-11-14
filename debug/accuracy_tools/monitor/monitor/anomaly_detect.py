import os
import sys
import statistics  as st
from abc import ABC
from typing import List
from collections import defaultdict
from dataclasses import dataclass, field
import pandas as pd
from torch.utils.tensorboard import SummaryWriter
from monitor.utils import print_info_log, check_file_valid_writable, make_file_safety, create_directory
from monitor.const import Const
from monitor.file_check import change_mode, FileCheckConst


class ScanRule(ABC):
    def apply(self, history, cur):
        raise NotImplementedError("abstract method apply is not implemented")

class AnomalyTurbulence(ScanRule):
    name = "AnomalyTurbulence"
    def __init__(self, threshold) -> None:
        self.threshold = threshold
    def apply(self, history, cur):
        baseline = st.mean(history) if isinstance(history, list) else history
        
        up_bound = baseline + baseline * self.threshold
        if baseline > 0:
            return cur > up_bound
        else:
            return cur < up_bound

class AnomalyScanner:

    @staticmethod
    def load_rules(specs: List[dict]):
        if specs is None:
            return []
        alert_rules = []
        for spec in specs:
            rule_cls_name = spec["rule_name"]
            rule_args = spec["args"]
            cur_module = sys.modules[__name__]
            rule_cls = getattr(cur_module, rule_cls_name)
            rule_instance = rule_cls(**rule_args)
            alert_rules.append(rule_instance)
        return alert_rules

    @staticmethod
    def scan(scan_rules: List[ScanRule], history, cur):
        anomaly = False
        for rule in scan_rules:
            anomaly = rule.apply(history, cur)
            if anomaly:
                return anomaly, rule.name
        return anomaly, None

class bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class AnomalyDataFactory(ABC):
    def __init__(self, rank, pp_stage, group_mates):
        super().__init__()
        self.rank = rank
        self.pp_stage = pp_stage
        self.group_mates = group_mates
        self.micro_step = 0
        self.vpp_stage = 0
        self.name2callid = {}
    
    def set_call_id(self, name2callid):
        """根据当前GradContext信息更新call_id vpp_stage等信息
        """
        self.name2callid = name2callid

    def create(self, tag_name, message, step):
        """如果检查出异常, 调用当前接口生成GradAnomalyData实例
        """
        param_name = tag_name.split('/')[0]
        call_id = self.name2callid.get(param_name,-1)
        if Const.VPP_SEP in param_name:
            vpp_stage = int(param_name.split(Const.VPP_SEP)[0])
        else:
            vpp_stage = 0

        return GradAnomalyData(
            self.rank,
            step,
            self.micro_step,
            self.pp_stage,
            self.vpp_stage,
            call_id,
            tag_name,
            message,
            self.group_mates
        )
    
@dataclass(eq=True)
class GradAnomalyData:
    rank: int = 0
    step: int = 0
    micro_step: int = 0
    pp_stage: int = 0
    vpp_stage: int = 0
    call_id: int = 0
    tag_name: str = field(default=None, compare=False)
    message: str = field(default="", compare=False)
    group_mates: list = field(default=None, compare=False)

    def __lt__(self, other):
        if not isinstance(other, GradAnomalyData):
            return NotImplemented
        if self.step != other.step:
            return self.step < other.step
        if self.micro_step != other.micro_step:
            return self.micro_step < other.micro_step
        if self.pp_stage != other.pp_stage:
            return self.pp_stage > other.pp_stage
        if self.vpp_stage != other.vpp_stage:
            return self.vpp_stage > other.vpp_stage
        if self.call_id != other.call_id:
            return self.call_id < other.call_id
        return False
    
    def __le__(self, other):
        if not isinstance(other, GradAnomalyData):
            return NotImplemented
        return self == other or self < other
    
    def to_dict(self):
        return self.__dict__
    
    def get_key(self):
        return ''.join(
            (str(self.tag_name), "_step_", str(self.step),  "_call_" , str(self.call_id)))

class BaseWriterWithAD:
    def __init__(self, path, ad_rules, job_id, anomaly_inform=False, anomaly_factory=None, ndigits=6):
        self.tag2scalars = {}
        self.ad_rules = ad_rules
        self.job_id = job_id
        self.anomaly_inform = anomaly_inform
        self.anomaly_factory = anomaly_factory
        self.anomalies = []
        self.ndigits = ndigits

    def get_anomalies(self):
        """返回已检测到的异常列表
        """
        return self.anomalies

    def clear_anomalies(self):
        self.anomalies.clear()

    def add_scalar(self, tag, scalar_value, global_step=None):
        detected = False
        if self.ad_rules:
            avg = self._update_tag2scalars(tag, scalar_value)
            detected, rule_name = self._ad(scalar_value, history=avg)
        if detected:
            exception_message = f"Rule {rule_name} reports anomaly signal in {tag} at step {global_step}."
            print_info_log(f"{bcolors.WARNING}> {exception_message}{bcolors.ENDC}")
            if self.anomaly_inform:
                self.anomaly_inform.run(exception_message, self.job_id)

            if self.anomaly_factory:
                self.anomalies.append(self.anomaly_factory.create(tag, exception_message, global_step))

    def _ad(self, scalar_value, history):
        return AnomalyScanner.scan(self.ad_rules, history, cur=scalar_value)

    def _update_tag2scalars(self, tag, scalar_value):
        """Update the average and count of a scalar value associated with a tag.

        This method is used to maintain a running average of scalar values for each tag.


        Args:
            tag (str): The tag identifier.
            scalar_value (float): The scalar value to be added.

        Returns:
            float: The average value before update.
        """
        if tag not in self.tag2scalars:
            self.tag2scalars[tag] = {'avg': scalar_value, 'count': 0}
        avg = self.tag2scalars[tag]['avg']
        new_avg = (avg * self.tag2scalars[tag]['count'] + scalar_value) / (self.tag2scalars[tag]['count'] + 1)
        self.tag2scalars[tag]['avg'] = new_avg
        self.tag2scalars[tag]['count'] += 1
        return avg


class CSVWriterWithAD(BaseWriterWithAD):
    def __init__(self, path, ad_rules, job_id, anomaly_inform=False, anomaly_factory=None, ndigits=6):
        super().__init__(path, ad_rules, job_id, anomaly_inform, anomaly_factory, ndigits)

        self.log_dir = path
        create_directory(path)
        self.context_dict = defaultdict(list)
        self.header = []
        
    def write_csv(self, prefix, step):
        if len(self.context_dict) == 0:
            return
        filepath = os.path.join(self.log_dir, f'{prefix}_{step}.csv')
        if not os.path.exists(filepath):
            make_file_safety(filepath)
            data_frame = pd.DataFrame(columns=self.header)
            data_frame.to_csv(filepath, index=False)
            change_mode(filepath, FileCheckConst.DATA_FILE_AUTHORITY)

        check_file_valid_writable(filepath)
        new_data = []
        for name, metric_value in self.context_dict.items():
            if Const.VPP_SEP not in name:
                new_data.append([name] + metric_value)
            else:
                new_data.append(name.split(Const.VPP_SEP) + metric_value)
        new_data = pd.DataFrame(new_data).round(self.ndigits)
        new_data.to_csv(filepath, mode='a+', header=False, index=False)
        self.context_dict = defaultdict(list)
    
    def add_scalar(self, tag, scalar_value, global_step):
        super().add_scalar(tag, scalar_value, global_step)

        name = tag[0].split('/')[0]
        self.context_dict[name].append(scalar_value.item())

    def close(self):
        pass
    
class SummaryWriterWithAD(SummaryWriter, BaseWriterWithAD):
    def __init__(self, path, ad_rules, job_id, anomaly_inform=False, anomaly_factory=None, ndigits=6): 
        super(SummaryWriter, self).__init__(path, ad_rules, job_id, anomaly_inform, anomaly_factory, ndigits)
        super().__init__(path)
        change_mode(path, FileCheckConst.DATA_DIR_AUTHORITY)
    
    def add_scalar(self, tag, scalar_value, global_step):
        super(SummaryWriter, self).add_scalar(tag, scalar_value, global_step)
        tag = f'{tag[0]}_{tag[1]}'
        return super().add_scalar(tag, scalar_value, global_step)
    