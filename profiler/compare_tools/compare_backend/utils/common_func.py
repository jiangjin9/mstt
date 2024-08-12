from decimal import Decimal

import numpy


def calculate_diff_ratio(base_value: float, comparison_value: float):
    if not base_value and not comparison_value:
        ratio = 1.0
    else:
        ratio = float('inf') if not base_value else comparison_value / base_value
    return [comparison_value - base_value, ratio]


def update_order_id(data_list: list):
    for index, data in enumerate(data_list):
        if data:
            data[0] = index + 1


def convert_to_float(data: any) -> float:
    try:
        float_value = float(data)
    except Exception:
        print('[ERROR] Invalid profiling data which failed to convert data to float.')
        return 0.0
    return float_value


def convert_to_decimal(data: any) -> Decimal:
    try:
        decimal_value = Decimal(data)
    except Exception:
        print('[ERROR] Invalid profiling data which failed to convert data to decimal.')
        return 0.0
    return decimal_value


def longest_common_subsequence_matching(base_ops: list, comparison_ops: list, name_func: any) -> list:
    if not comparison_ops:
        result_data = [None] * len(base_ops)
        for index, value in enumerate(base_ops):
            result_data[index] = [value, None]
        return result_data
    if not base_ops:
        result_data = [None] * len(comparison_ops)
        for index, value in enumerate(comparison_ops):
            result_data[index] = [None, value]
        return result_data

    comparison_len, base_len = len(comparison_ops), len(base_ops)
    if comparison_len * base_len > 50 * 10 ** 8:
        print('[WARNING] The comparison time is expected to exceed 30 minutes, if you want to see the results quickly, '
              'you can restart comparison task and turn on the switch --disable_details.')
    dp_flag = set()  # flag for only comparison op
    pre_list = [0] * (base_len + 1)
    cur_list = [0] * (base_len + 1)

    comparison_index = 1
    all_base_data = [hash(name_func(op)) for op in base_ops]
    all_comparison_data = [hash(name_func(op)) for op in comparison_ops]
    for comparison_data in iter(all_comparison_data):
        base_index = 1
        for base_data in all_base_data:
            if comparison_data == base_data:
                cur_list[base_index] = pre_list[base_index - 1] + 1
            else:
                only_base = cur_list[base_index - 1]
                only_comparison = pre_list[base_index]
                if only_base < only_comparison:
                    dp_flag.add(comparison_index * base_len + base_index)
                    cur_list[base_index] = only_comparison
                else:
                    cur_list[base_index] = only_base
            base_index += 1
        pre_list = cur_list
        comparison_index += 1

    matched_op = []
    comparison_index, base_index = comparison_len, base_len
    while comparison_index > 0 and base_index > 0:
        base_data = base_ops[base_index - 1]
        comparison_data = comparison_ops[comparison_index - 1]
        if all_base_data[base_index - 1] == all_comparison_data[comparison_index - 1]:
            matched_op.append([base_data, comparison_data])
            comparison_index -= 1
            base_index -= 1
        elif (comparison_index * base_len + base_index) in dp_flag:
            matched_op.append([None, comparison_data])
            comparison_index -= 1
        else:
            matched_op.append([base_data, None])
            base_index -= 1
    while comparison_index > 0:
        matched_op.append([None, comparison_ops[comparison_index - 1]])
        comparison_index -= 1
    while base_index > 0:
        matched_op.append([base_ops[base_index - 1], None])
        base_index -= 1
    matched_op.reverse()
    return matched_op


def longest_common_subsequence_matching_new(base_ops: list, comparison_ops: list, name_func: any) -> list:
    if not comparison_ops:
        result_data = [None] * len(base_ops)
        for index, value in enumerate(base_ops):
            result_data[index] = [value, None]
        return result_data

    result_data = []
    base_ops_name_map = {}
    base_index = 0
    for op in base_ops:
        base_ops_name_map.setdefault(name_func(op), []).append(base_index)
        base_index += 1
    lis_list = []
    comparison_index_lis_map = {}
    comparison_index = 0
    for op in comparison_ops:
        in_base_ops_index = base_ops_name_map.get(name_func(op), [])
        in_base_ops_index.reverse()
        for base_index in in_base_ops_index:
            comparison_index_lis_map[len(lis_list)] = comparison_index
            lis_list.append(base_index)
        comparison_index += 1
    lis_result = SequenceOfLIS(lis_list)
    base_index, comparison_index = 0, 0
    for index in lis_result:
        matched_base_index = lis_list[index]
        matched_comparison_index = comparison_index_lis_map.get(index)
        while base_index < matched_base_index:
            result_data.append([base_ops[base_index], None])
            base_index += 1
        while comparison_index < matched_comparison_index:
            result_data.append([None, comparison_ops[comparison_index]])
            comparison_index += 1
        result_data.append([base_ops[matched_base_index], comparison_ops[matched_comparison_index]])
        base_index += 1
        comparison_index += 1
    while base_index < len(base_ops):
        result_data.append([base_ops[base_index], None])
        base_index += 1
    while comparison_index < len(comparison_ops):
        result_data.append([None, comparison_ops[comparison_index]])
        comparison_index += 1
    return result_data


def SequenceOfLIS(nums: List[int]) -> int:
    """
    返回最长递增序列，以输入list的index表示
    """
    recall_list = [None] * len(nums)
    lis_length = [0]
    for index, num in enumerate(nums):
        if not index:
            continue
        if num > nums[lis_length[-1]]:
            lis_length.append(index)
            recall_list[index] = lis_length[-1]
        else:
            l, r = 0, len(lis_length) - 1
            loc = r
            while l <= r:
                mid = (l + r) // 2
                if nums[lis_length[mid]] >= num:
                    loc = mid
                    r = mid - 1
                else:
                    l = mid + 1
            lis_length[loc] = index
            if loc > 0:
                recall_list[index] = lis_length[loc - 1]
    result = [nums[lis_length[-1]]]
    pre_index = lis_length[-1]
    while pre_index is not None:
        result.append(nums[pre_index])
        pre_index = recall_list[pre_index]
    return result.reservse()