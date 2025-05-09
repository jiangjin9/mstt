# Change Log

All notable changes to the "MindStudio Debug VSCode Plugin" extension will be documented in this file.

Check [Keep a Changelog](http://keepachangelog.com/) for recommendations on how to structure this file.

## [Unreleased] - 2024-01-19

- Initial release

## [v0.0.1] - 2024-07-08

### Added

- 支持单步调试、变量查询、寄存器查询、内存查询、日志打印等通用功能
- 支持切核功能，多核切换代码高亮自动跳转
- 支持读取配置文件中的环境变量信息
- 支持算子二进制的可选参数配置

### Fixed

- 修复鼠标悬浮变量上退出问题
- 修复内存查询数据量过大卡死问题

## [v0.0.2] - 2024-07-22

### Added

- 支持msdebugMiPath缺省配置
- 支持日志过滤仅打印debug console日志

### Changed

- 更改协议为MIT

## [v0.0.3] - 2024-07-23

### Fixed

- 修复调试时多核同时步进问题，保持单核调试

## [v0.0.4] - 2024-07-25

### Changed

- 更改软件名称
- 更改copyright，NOTICE内容
- 更新ChangeLog内容

## [v0.0.5] - 2024-08-13

### Added

- 新增CANN和HDK版本信息的加载打印
- ReadMe增加CANN包下载链接

### Changed

- 切核功能更新，面板升级成按钮切换方式

### Fixed

- 隐藏切核和寄存器的默认打印
- 消除切核信息的换行符
- 修复特殊类型tensor的变量查看报错

## [v1.0.0] - 2024-09-18

### Changed

- 查看变量内存方式从变量栏和watch栏中右键变量方式，改成在代码编辑区右键变量点击Read Memory菜单跳转到内存查看页面
- 查看内存页面优化成自定义界面，不再依赖Hex-editor插件

### Added

- 查看内存页面新增支持显示内存位置、内存地址、内存大小、数据个数、数据类型和列数，hover内存值时支持查看内存值和地址值，从变量右键跳转查看内存查看页面时，支持切换数据类型和列数改变内存展示效果
- 新增支持从右下角的Read Memory菜单项跳转到内存查看页面，支持手动输入内存位置、内存地址、内存大小来进行自定义内存位置的内存查看