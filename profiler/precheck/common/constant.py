import os
import stat

class Constant:
    DEFAULT_SPLIT_FILE_SIZE = 15*1024 # 便于测试多文件split，默认split size设为15k
    MASTER_RANK_MEMORY_ON_CHIP = 10*1024*1024*1024 # 10GB 片上内存可用显存来传输数据
    UNZIP_DISK_SIZE_RAIO = 1.0 #需要x倍压缩文件的空间进行解压操作
    DEFAULT_TIME_OUT = 1200