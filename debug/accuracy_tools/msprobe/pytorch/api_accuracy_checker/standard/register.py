
from msprobe.pytorch.api_accuracy_checker.compare.compare_utils import absolute_standard_api, binary_standard_api, \
    ulp_standard_api, thousandth_standard_api


class ComparisonRegistry:
    def __init__(self):
        self.comparison_functions = {}
        self.standard_categories = {
            'absolute_threshold': absolute_standard_api,
            'binary_consistency': binary_standard_api,
            'ulp_compare': ulp_standard_api,
            'thousandth_threshold': thousandth_standard_api
        }

    def register(self, standard, func):
        self.comparison_functions[standard] = func
    
    def get_standard_category(self, api_name):
    # 遍历字典，确定api_name属于哪个类别
        for  name, category in self.standard_categories.items():
            if api_name in category:
                return name
        return "benchmark"


    def get_comparison_function(self, api_name):
        standard = self.get_standard_category(api_name)
        return self.comparison_functions.get(standard)

# 创建一个比较注册器
# registry = ComparisonRegistry()

# # 注册比较函数
# registry.register('thousandth', record_thousandth_threshold_result)
# registry.register('binary', record_binary_consistency_result)
# registry.register('absolute', record_absolute_threshold_result)
# registry.register('ulp', record_ulp_compare_result)

# def compare_api(api_name, compare_column, row_npu):
#     new_status = None

#     # 获取比较函数
#     comparison_func = registry.get_comparison_function(api_name)

#     if comparison_func:
#         new_status = comparison_func(compare_column, row_npu)

#     return new_status