"""路徑片段與檔名驗證，避免儲存操作超出根目錄。"""


def validate_segment(value: str) -> str:
    if (not isinstance(value, str) or not value or value in {".", ".."}
            or any(character in value for character in ("/", "\\", "\x00"))):
        raise ValueError("儲存路徑名稱無效。")
    return value
