import math
import os
import torch.distributed as dist
from profiler.precheck.common.singleton import singleton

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
        self.max_splits = math.ceil(self.max_file_sizes/split_file_size)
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
            groups = [x for x in range(self._group_rank * self._rank_size, (self._group_rank+1) * self._rank_size)]
            self._local_group = dist.new_group(ranks = groups)
        return self._local_group
    
    def add_rank_sub_group(self, sub_group, ranks, file_sizes, file_hashes):
        for rank in ranks:
            self._sub_group_dict[rank] = SubGroup(group=sub_group, master_rank=ranks[0], ranks=ranks, file_sizes=file_sizes, file_hashes=file_hashes)
    
    def get_rank_sub_group(self, rank):
        if rank in self._sub_group_dict:
            return self._sub_group_dict[rank]
        else:
            return None
    

                