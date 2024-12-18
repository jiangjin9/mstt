import math
import os
import torch.distributed as dist
from profiler.precheck.common.singleton import singleton


class EnvGroup:
    def __init__(self, rank, local_rank, world_size, master_addr, master_port, group_rank, local_world_size):
        self.rank = rank
        self.local_rank = local_rank
        self.world_size = world_size
        self.master_addr = master_addr
        self.master_port = master_port
        self.group_rank = group_rank
        self.local_world_size = local_world_size
        self.check_all_attribute()

    def check_all_attribute(self):
        if not isinstance(self.rank, int):
            raise ValueError('rank must be an integer')

        if not isinstance(self.local_rank, int):
            raise ValueError('local_rank must be an integer')

        if not isinstance(self.world_size, int):
            raise ValueError('world_size must be an integer')

        if not isinstance(self.master_addr, str):
            raise ValueError('master_addr must be an string')

        if not isinstance(self.master_port, int):
            raise ValueError('master_port must be an integer')

        if not isinstance(self.group_rank, int):
            raise ValueError('group_rank must be an integer')

        if not isinstance(self.local_world_size, int):
            raise ValueError('local_world_size must be an integer')

        if not (dist.is_available() and dist.is_initialized()):
            raise RuntimeError("Distributed environment is not available")


class SubGroup:
    def __init__(self, group, master_rank, ranks, file_sizes, file_hashes):
        self.group = group
        self.master_rank = master_rank
        self.ranks = ranks
        self.file_sizes = file_sizes
        self.file_hashes = file_hashes
        self.max_file_sizes = max(file_sizes)
        self.split_file_size = None
        self.splits = None
        self.max_splits = None

    def split_size(self, split_file_size):
        self.split_file_size = split_file_size
        self.splits = []
        self.max_splits = math.ceil(self.max_file_sizes / split_file_size)
        for file_size in self.file_sizes:
            cur_splits = []
            for _ in range(self.max_splits):
                if file_size > 0:
                    cur_splits.append(min(split_file_size, file_size))
                else:
                    cur_splits.append(0)
                file_size -= split_file_size
            self.splits.append(cur_splits)


@singleton
class GroupManager:
    _initialized = False

    def __init__(self):
        if not self._initialized:
            self._rank = int(os.environ['RANK'])
            self._local_rank = int(os.environ['LOCAL_RANK'])
            self._world_size = int(os.environ['WORLD_SIZE'])
            self._group_rank = int(os.environ['GROUP_RANK'])
            self._rank_size = int(os.environ['LOCAL_WORLD_SIZE'])
            self._local_group = None
            self._node_group = None
            self._sub_group_dict = {}

    @staticmethod
    def set_env(slave_env: EnvGroup):
        os.environ["RANK"] = str(slave_env.rank)
        os.environ["LOCAL_RANK"] = str(slave_env.local_rank)
        os.environ["WORLD_SIZE"] = str(slave_env.world_size)
        os.environ["MASTER_ADDR"] = slave_env.master_addr
        os.environ["MASTER_PORT"] = str(slave_env.master_port)
        os.environ["GROUP_RANK"] = str(slave_env.group_rank)
        os.environ["LOCAL_WORLD_SIZE"] = str(slave_env.local_world_size)

    def get_rank(self):
        return self._rank

    def get_local_rank(self):
        return self._local_rank

    def get_world_size(self):
        return self._world_size

    def get_rank_size(self):
        return self._rank_size

    def get_group_rank(self):
        return self._group_rank

    def get_local_group(self):
        if self._local_group is None:
            groups = [x for x in range(self._group_rank * self._rank_size, (self._group_rank + 1) * self._rank_size)]
            self._local_group = dist.new_group(ranks=groups)
        return self._local_group

    def add_rank_sub_group(self, sub_group, ranks, file_sizes, file_hashes):
        for rank in ranks:
            self._sub_group_dict[rank] = SubGroup(group=sub_group, master_rank=ranks[0], ranks=ranks,
                                                  file_sizes=file_sizes, file_hashes=file_hashes)

    def get_rank_sub_group(self, rank):
        if rank in self._sub_group_dict:
            return self._sub_group_dict[rank]
        else:
            return None
