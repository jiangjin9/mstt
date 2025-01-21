# utils/global_state.py

# 模块级全局变量
_state = {'logdir': '', "current_tag": '', "current_file_path": '', 'current_file_data': {}}


def init_defaults():
    """
    初始化全局变量的默认值
    """
    global _state
    _state = {'logdir': '', "current_tag": '', "current_file_path": '', 'current_file_data': {}}


def set_global_value(key, value):
    """
    设置全局变量的值
    """
    _state[key] = value


def get_global_value(key, default=None):
    """
    获取全局变量的值
    """
    return _state.get(key, default)


def reset_global_state():
    """
    重置所有全局变量为默认值
    """
    init_defaults()
