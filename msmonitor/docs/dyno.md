# dyno介绍

dyno负责发送dyno CLI的RPC请求，触发nputrace和npumonitor功能。

- dyno 可以通过命令行方法开启

```bash
# 方法2：命令行执行
dyno --certs-dir /home/server_certs nputrace --start-step 10
```

## dyno常用参数或子命令

| 命令          | 参数类型   | 说明                                                    | 是否必选 |
|-------------|--------|-------------------------------------------------------|:----:|
| --hostname  | String | dynolog daemon进程的主机名，默认值localhost                     |  N   |
| --port      |  i32   | dynolog daemon进程监听的端口号，默认值1778                        |  N   |
| --certs-dir | String | 用于指定dyno与dynolog RPC通信时TLS证书的路径，当值为`NO_CERTS`时不使用证书校验 |  Y   |
| status      | action | 用户是否查询nputrace或者npu-monitor进程的状态，默认不启动                |  N   |
| nputrace    | action | 是否发送nputrace相关消息到dynolog daemon中，默认不启用                |  N   |
| npu-monitor | action | 是否发送npu-monitor相关消息到dynolog daemon中，默认不启用             |  N   |

