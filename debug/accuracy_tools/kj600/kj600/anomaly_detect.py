import statistics  as st
from abc import ABC
from typing import List
import sys
from dataclasses import dataclass, field
from torch.utils.tensorboard import SummaryWriter
from collections import defaultdict
from kj600.utils import print_info_log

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
        self.call_id = 0
        self.micro_step = 0
        self.vpp_stage = 0
    
    def set_context(self, context):
        """根据当前GradContext信息更新call_id vpp_stage等信息
        """
        if hasattr(context, "call_id"):
            self.call_id = context.call_id
        if hasattr(context, "vpp_stage"):
            self.vpp_stage = context.vpp_stage    
        
    def create(self, tag_name, message, step):
        """如果检查出异常, 调用当前接口生成GradAnomalyData实例
        """
        return GradAnomalyData(
            self.rank,
            step,
            self.micro_step,
            self.pp_stage,
            self.vpp_stage,
            self.call_id,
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

class SummaryWriterWithAD(SummaryWriter):
    def __init__(self, path, ad_rules, job_id, anomaly_inform=False, anomaly_factory=None):
        super().__init__(path)
        self.tag2scalars = defaultdict(list)
        self.ad_rules = ad_rules
        self.job_id = job_id
        self.anomaly_inform = anomaly_inform
        self.anomaly_factory = anomaly_factory
        self.anomalies = []
    
    def add_scalar(self, tag, scalar_value, global_step=None, walltime=None, new_style=False, double_precision=False):
        new_avg = avg = scalar_value
        if tag in self.tag2scalars:
            N = len(self.tag2scalars[tag])
            _, avg = self.tag2scalars[tag][-1]
            new_avg = (avg*N + scalar_value)/(N + 1)
        self.tag2scalars[tag].append((scalar_value, new_avg))    
        detected, rule_name = self._ad(scalar_value, history=avg)
        if detected:
            exception_message = f"Rule {rule_name} reports anomaly signal in {tag} at step {global_step}."
            print_info_log(f"{bcolors.WARNING}> {exception_message}{bcolors.ENDC}")
            if self.anomaly_inform:
                self.anomaly_inform.run(exception_message, self.job_id)
            if self.anomaly_factory:
                self.anomalies.append(self.anomaly_factory.create(tag, exception_message, global_step))
        return super().add_scalar(tag, scalar_value, global_step, walltime, new_style, double_precision)

    def get_anomalies(self):
        """返回已检测到的异常列表
        """
        return self.anomalies

    def clear_anomalies(self):
        self.anomalies.clear()
    
    def _ad(self, scalar_value, history):
        return AnomalyScanner.scan(self.ad_rules, history, cur=scalar_value)
    