"""資源管理工具（Resource Manager）

此模組提供安全的 Excel 檔案操作資源管理功能，取代不安全的 taskkill 機制。

設計原則：
- 使用 Context Manager 確保資源正確釋放
- 檔案鎖定偵測與自動重試機制
- 跨平台支援（portalocker）
- 明確的錯誤處理與異常

版本：1.0
最後更新：2025-11-18
"""

import logging
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

import portalocker

logger = logging.getLogger(__name__)


class FileLockedError(Exception):
    """檔案被鎖定錯誤

    當檔案被其他程式鎖定且重試失敗時拋出此異常。
    """
    pass


@contextmanager
def safe_excel_operation(
    filepath: Path,
    operation: str = "write",
    max_retries: int = 3,
    retry_delay: float = 2.0
) -> Generator[Path, None, None]:
    """安全的 Excel 操作 Context Manager

    提供：
    - 檔案鎖定保護
    - 自動重試機制
    - 異常處理與清理

    使用範例：
        >>> from pathlib import Path
        >>> import pandas as pd
        >>> with safe_excel_operation(Path("output.xlsx")) as filepath:
        ...     df.to_excel(filepath, engine='openpyxl')

    Args:
        filepath: Excel 檔案路徑
        operation: "read" | "write"（保留參數，未來可擴充不同操作模式）
        max_retries: 最大重試次數
        retry_delay: 重試延遲（秒）

    Yields:
        Path: Excel 檔案路徑（可直接用於檔案操作）

    Raises:
        FileLockedError: 檔案被鎖定且重試失敗
        Exception: 其他錯誤
    """
    lock_file_path = filepath.with_suffix(filepath.suffix + ".lock")
    lock_file = None

    for attempt in range(max_retries):
        try:
            # 嘗試取得鎖
            lock_file = open(lock_file_path, 'w')
            portalocker.lock(lock_file, portalocker.LOCK_EX | portalocker.LOCK_NB)

            # 成功取得鎖，執行操作
            yield filepath
            break

        except portalocker.LockException:
            # 檔案被鎖定
            if attempt < max_retries - 1:
                logger.warning(
                    f"檔案被鎖定：{filepath}，{retry_delay} 秒後重試 "
                    f"（{attempt + 1}/{max_retries}）"
                )
                time.sleep(retry_delay)
            else:
                error_msg = f"檔案 {filepath} 被鎖定，重試 {max_retries} 次後仍失敗"
                logger.error(error_msg)
                raise FileLockedError(error_msg)

        except Exception as e:
            # 其他錯誤
            logger.error(f"操作失敗：{e}", exc_info=True)
            raise

        finally:
            # 釋放鎖
            if lock_file:
                try:
                    portalocker.unlock(lock_file)
                    lock_file.close()
                    if lock_file_path.exists():
                        lock_file_path.unlink()
                except Exception:
                    # 清理失敗時靜默處理（避免覆蓋原始異常）
                    pass


def wait_for_file_unlock(filepath: Path, timeout: int = 30) -> bool:
    """等待檔案解鎖

    輪詢檔案鎖定狀態，直到解鎖或逾時。

    Args:
        filepath: 檔案路徑
        timeout: 等待逾時（秒）

    Returns:
        bool: True 表示解鎖成功，False 表示逾時

    Examples:
        >>> from pathlib import Path
        >>> if wait_for_file_unlock(Path("data.xlsx"), timeout=30):
        ...     print("檔案已解鎖")
        ... else:
        ...     print("等待逾時")
    """
    if not filepath.exists():
        return True  # 檔案不存在視為未鎖定

    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            # 嘗試開啟檔案（非阻塞排他鎖）
            with open(filepath, 'a') as f:
                portalocker.lock(f, portalocker.LOCK_EX | portalocker.LOCK_NB)
                portalocker.unlock(f)
            return True
        except portalocker.LockException:
            # 仍被鎖定，繼續等待
            time.sleep(1)
        except Exception:
            # 其他錯誤（例如權限問題）視為未鎖定
            return False

    return False
