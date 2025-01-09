from copy import deepcopy


class DistributeManager:
    def __init__(self, args):
        self.master_addr = args.master_addr
        self.master_port = args.master_port
        self.nnodes = args.nnodes
        self.nproc_per_node = args.nproc_per_node
        self.node_rank = args.node_rank

        self.local_rank = 0
        self.rank = self.local_rank + self.node_rank * self.nproc_per_node

        self.world_size = self.nnodes * self.nproc_per_node
        self.local_world_size = self.nproc_per_node

        self.group_rank = -1
    
    def __repr__(self):
        """
        Custom __repr__ method to print out the object in a human-readable format
        """
        return (f"DistributeManager(master_addr='{self.master_addr}', "
                f"master_port='{self.master_port}', nnodes={self.nnodes}, "
                f"nproc_per_node={self.nproc_per_node}, node_rank={self.node_rank}, "
                f"local_rank={self.local_rank}, rank={self.rank}, "
                f"world_size={self.world_size}, local_world_size={self.local_world_size}, "
                f"group_rank={self.group_rank})")

    def update_local_rank(self, local_rank: int):
        self.local_rank = local_rank
        self.rank = self.local_rank + self.node_rank * self.nproc_per_node
        return deepcopy(self)

    def get_dist_env_data(self):
        self.rank = self.local_rank + self.node_rank * self.nproc_per_node

        data = {
            "MASTER_ADDR": self.master_addr,
            "MASTER_PORT": self.master_port,
            "LOCAL_RANK": self.local_rank,
            "GROUP_RANK": self.group_rank,
            "NODE_RANK": self.node_rank,
            "RANK": self.rank,
            "WORLD_SIZE": self.world_size,
            "LOCAL_WORLD_SIZE": self.local_world_size,
        }

        for k in data:
            data[k] = str(data[k])
        return data
