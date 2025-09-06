# 异常检测样例介绍

## 内存检测样例

用于展示内存检测的异常用例在 `memcheck` 目录下，各样例的功能说明如下：

| 样例 | 说明 |
|---|---|
| illegal_align | 用于展示非法对齐访问异常检测的样例 |
| illegal_read_and_write | 用于展示非法读写异常检测的样例 |
| out_of_bound | 用于展示多核内存踩踏异常检测的样例 |
| memory_leak | 用于展示内存泄漏异常检测的样例 |
| illegal_free | 用于展示内存非法释放异常检测的样例 |
| memory_unused | 用于展示内存未使用异常检测的样例 |

## 竞争检测样例

用于展示竞争检测的异常用例在 `racecheck` 目录下，各样例的功能说明如下：

| 样例 | 说明 |
|---|---|
| raw_error | 用于展示 read-after-write 竞争检测的样例 |