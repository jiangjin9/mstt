UNUSED_VARIABLE = "unused"


def test_eval(eval_str):
    """
        使用危险函数
    Args:
        eval_str:

    Returns:

    """
    return eval(eval_str)


def test_if_none():
    """
        if none代替 var == none判断
    Returns:

    """
    var = None

    if var == None:
        return "a"
    else:
        return "b"
