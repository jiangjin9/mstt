# MindStudio Insight 插件
![Build Status](https://img.shields.io/badge/build-passing-brightgreen)
![Commit Activity](https://img.shields.io/badge/commit%20activity-high-red)
![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)

# 愿景
通过开源社区及插件形式，让众多开发者的参与到MindStudio Insight的非核心特性开发，开发者也可以通过插件快速适配自己的需求和场景，并推广给其它用户，构建起良好的生态环境

# 插件开发环境

| 项目      | 说明                               |
|---------|----------------------------------|
| 操作系统版本  | ubuntu18.04及以上                   |
| 编译器版本   | GCC_7.3.0/Mingw64_11.0.0/Clang12 |
| Glibc   | 2.1~2.4                          |
| Glibcxx | 3.4                              |
| Node.js | 22+                              |


**注意：更高版本的操作系统和编译器可能导致CAPI不兼容，造成插件不能导入等错误**

# 插件开发指南
[插件开发指南](document/插件开发指南.md)

# 插件Demo工程
[HTTP类型插件Demo](Example/HttpPluginExample)
[WebSocket类型插件Demo](Example/WebSocketPluginExample)

# 现有插件
+ Scalar: 训练过程中标量可视化工具
+ Histogram: 训练过程中直方图数据可视化工具
+ ModelVis： 模型可视化工具