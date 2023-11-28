### **昇腾亲和性CPU绑核工具** 

###  **介绍** 
昇腾亲和性CPU绑核工具支持用户无需侵入式修改工程，直接运行工具即可实现按亲和性策略绑核，提升推理或训练性能。

###  **使用方式** 
1.

2.

### **使用须知
1.使用工具前应提前安装pstree工具，参考命令yum install -y psmisc或apt -y install psmisc

2.使用前手动执行npu-smi info -t topo，出现如下样例结果，说明环境支持绑核，否则请将环境驱动包升级到
	   NPU0       NPU1       NPU2       NPU3       NPU4       NPU5       NPU6       NPU7       CPU Affinity
NPU0       X          HCCS       HCCS       HCCS       PHB        SYS        SYS        SYS        144-167
NPU1       HCCS       X          HCCS       HCCS       SYS        PHB        SYS        SYS        96-119
NPU2       HCCS       HCCS       X          HCCS       SYS        SYS        PHB        SYS        48-71
NPU3       HCCS       HCCS       HCCS       X          SYS        SYS        SYS        PHB        0-23
NPU4       PHB        SYS        SYS        SYS        X          HCCS       HCCS       HCCS       144-167
NPU5       SYS        PHB        SYS        SYS        HCCS       X          HCCS       HCCS       96-119
NPU6       SYS        SYS        PHB        SYS        HCCS       HCCS       X          HCCS       48-71
NPU7       SYS        SYS        SYS        PHB        HCCS       HCCS       HCCS       X          0-23






 




