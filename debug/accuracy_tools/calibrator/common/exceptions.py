
class CodedException(Exception):
    def __init__(self, code, error_info=''):
        self.error_info = self.err_strs.get(code) + error_info

    def __str__(self):
        return self.error_info


class CalibratorException(CodedException):
    INVALID_PARAM_ERROR = 0

    err_strs = {
        INVALID_PARAM_ERROR: "[calibrator] 无效参数： "
    }


class FileCheckException(CodedException):
    INVALID_FILE_ERROR = 0
    FILE_PERMISSION_ERROR = 1
    SOFT_LINK_ERROR = 2
    ILLEGAL_PATH_ERROR = 3
    ILLEGAL_PARAM_ERROR = 4
    FILE_TOO_LARGE_ERROR = 5

    err_strs = {
        SOFT_LINK_ERROR: "[calibrator] 检测到软链接： ",
        FILE_PERMISSION_ERROR: "[calibrator] 文件权限错误： ",
        INVALID_FILE_ERROR: "[calibrator] 无效文件： ",
        ILLEGAL_PATH_ERROR: "[calibrator] 非法文件路径： ",
        ILLEGAL_PARAM_ERROR: "[calibrator] 非法打开方式： ",
        FILE_TOO_LARGE_ERROR: "[calibrator] 文件过大： "
    }


class ParseJsonException(CodedException):
    UnexpectedNameStruct = 0
    InvalidDumpJson = 1
    err_strs = {
        UnexpectedNameStruct: "[calibrator] Unexpected name in json: ",
        InvalidDumpJson: "[calibrator] json格式不正确: ",
    }


class ScopeException(CodedException):
    InvalidApiStr = 0
    InvalidScope = 1
    ArgConflict = 2
    err_strs = {
        InvalidApiStr: "[calibrator] Invalid api_list: ",
        InvalidScope: "[calibrator] Invalid scope: ",
        ArgConflict: "[calibrator] Scope and api_list conflict: ",
    }


class RepairException(CodedException):
    InvalidRepairType = 0
    err_strs = {
        InvalidRepairType: "[calibrator] Invalid repair_type: "
    }


class StepException(CodedException):
    InvalidPostProcess = 0
    err_strs = {
        InvalidPostProcess: "[calibrator] 错误的step后处理配置: ",
    }
