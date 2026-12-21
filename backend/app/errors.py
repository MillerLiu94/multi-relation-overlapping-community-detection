"""領域錯誤型別，讓 HTTP 層依語意而非猜測內建例外對應狀態碼。"""


class ConflictError(ValueError):
    """要求的操作與目前資料或工作狀態衝突（HTTP 409）。"""


class NotFoundError(FileNotFoundError):
    """指定的資料集、版本、工作或紀錄不存在（HTTP 404）。"""
