from dataclasses import dataclass, field
from typing import List

@dataclass
class InitProcessGroupStat:
    global_group_init: float = None
    sub_group_init: List[float] = field(default_factory=list) #wait time, transfer time
    def sum_transfer_time(self):
        return self.global_group_init + self.sub_group_init[1]
    
    def to_str_list(self):
        str_list = ['[InitPGStat]:']
        str_list.append('  global group init: %f seconds:' % self.global_group_init)
        str_list.append('  sub group init: %f seconds:' % self.sub_group_init[1])
        return str_list 

@dataclass
class ComStat:
    gather_file_size: List[float] = field(default_factory=list)
    broad_splits: List[float] = field(default_factory=list)
    gather_file_splits: List[List[float]] = field(default_factory=list)
    def sum_transfer_time(self):
        return self.gather_file_size[1] + self.broad_splits[1]
    
    def to_str_list(self):
        str_list = ['[ComStat]:']
        str_list.append('  gather file size: %f seconds:' % self.gather_file_size[1])
        str_list.append('  broad splits: %f seconds:' % self.broad_splits[1])
        file_split_times = [t[1] for t in self.gather_file_splits]
        str_list.append('  gather file splits: %s seconds:' % file_split_times)
        return str_list 

@dataclass
class DiskStat:
    memory_on_chip: List[List[float]] = field(default_factory=list)
    ram_disk: List[List[float]] = field(default_factory=list)
    
    concat_file: List[float] = field(default_factory=list)
    hash_output_file: List[float] = field(default_factory=list)
    
    read_input_file_splits: List[float] = field(default_factory=list)
    hash_input_file: float = None
    
    def to_str_list(self):
        str_list = ['[DiskStat]:']
        if len(self.memory_on_chip) > 0:
            for memory_on_chip, ram_disk in zip(self.memory_on_chip, self.ram_disk):
                str_list.append('  File Split: ')
                str_list.append('    hdm_ram time: %s' % memory_on_chip)
                str_list.append('    ram_disk time: %s' % ram_disk)
            str_list.append('  concat file time for slave ranks: %s' % self.concat_file)
            str_list.append('  verify file hash time for slave ranks: %s' % self.hash_output_file)
            
        #slave node
        else:
            str_list.append('  hash file time: %s' % self.hash_input_file)
            str_list.append('  read file split times: %s' % self.read_input_file_splits)

        return str_list 
        

@dataclass
class TimeStat:
    init_pg_stat: InitProcessGroupStat = field(default_factory=InitProcessGroupStat)
    com_stat: ComStat = field(default_factory=ComStat)
    disk_stat: DiskStat = field(default_factory=DiskStat) 

    #print it for logging, 应当区分master node rank与slave node。
    def to_string(self):
        str_list = ['[TimeStat]:']
        str_list.extend('  %s' %s for s in self.init_pg_stat.to_str_list())
        str_list.extend('  %s' %s for s in self.com_stat.to_str_list())
        str_list.extend('  %s' %s for s in self.disk_stat.to_str_list())
        return '\n'.join(str_list)
