### **昇腾亲和性CPU绑核工具** 

###  **介绍** 
昇腾亲和性CPU绑核工具支持用户无需侵入式修改工程，直接运行工具即可实现按亲和性策略绑核，提升推理或训练性能。

###  **使用方式** 
1.命令行输入python3 bind_core.py -app/--application="inference/train cmd"（如果命令含多个参数，放在双引号中）
该方式会在拉起任务后，监测任务进程，并实施绑核，直至任务进程结束。

2.推理或训练任务已经拉起，命令行输入python3 bind_core.py。该方式会循环查找使用到NPU卡的任务进程，并实施绑核。

### **使用须知
1.该脚本会在拉起后查找使用到NPU卡的进程，每次查找10s，循环5次。如果找不到进程，会超时退出。

2.使用工具前应提前安装pstree工具，参考命令yum install -y psmisc或apt -y install psmisc。

3.使用前手动执行npu-smi info -t topo，出现如下样例结果，说明环境支持绑核，否则请将环境驱动包升级到Ascend HDK 23.0.RC2以上版本。

![输入图片说明](image.png)
 




