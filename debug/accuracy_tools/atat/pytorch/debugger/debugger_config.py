from ..common import print_warn_log_rank_0, seed_all


class DebuggerConfig:
    def __init__(self, common_config, task_config):
        self.dump_path = common_config.dump_path
        self.task = common_config.task
        self.rank = common_config.rank
        self.step = common_config.step
        self.level = common_config.level
        self.seed = common_config.seed
        self.is_deterministic = common_config.is_deterministic
        self.scope = task_config.scope
        self.list = task_config.list
        self.data_mode =  task_config.data_mode
        self.baackward_input = task_config.backward_input
        self.summary_mode = task_config.summary_mode
        self.overflow_check = task_config.overflow_check
        self.repair_type = None
        self.repair_scope = None
        self.repair_api_str = None
        self.on_step_end = None

        self.check()
        if self.step:
            self.step.sort()
        seed_all(self.seed, self.is_deterministic)

    def check(self):
        self._check_rank()
        self._check_step()
        return True

    def _check_rank(self):
        if self.rank:
            for rank_id in self.rank:
                if not isinstance(rank_id, int) or rank_id < 0:
                    raise ValueError(f"rank {self.rank} must be a positive integer.")
            else:
                print_warn_log_rank_0(f"Rank argument is provided. Only rank {self.rank} data will be dumpped.")

    def _check_step(self):
        if not isinstance(self.step, list):
            raise ValueError(f"step {self.step} should be list")
        for s in self.step:
            if not isinstance(s, int):
                raise ValueError(f"step element {s} should be int")