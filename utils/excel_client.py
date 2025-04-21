"""Excel 操作抽象介面（OpenPyXL-only 策略）

此模組定義 Excel 操作的抽象介面，提供跨平台的 Excel 檔案讀寫能力。

⚠️ Phase 1-1 重大變更（2025-11-19）：
- 完全移除 COM (pywin32) 支援
- OpenPyXL 是唯一授權實作
- 所有平台（macOS, Linux, Windows）行為一致

設計原則：
- 純 Python 實作，無需 Microsoft Office
- 所有方法都是跨平台的（基於 OpenPyXL）
- 不包含 Windows 特定功能（如 RefreshAll、taskkill、COM）
- 明確的成功/失敗返回值（Dict 格式）
- 不維持「開啟狀態」（OpenPyXL 是即時讀寫）

版本：2.0（OpenPyXL-only）
最後更新：2025-11-19
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from pathlib import Path


class ExcelClient(ABC):
    """Excel 操作抽象介面

    此介面定義所有 Excel 客戶端實作必須提供的方法。
    預設實作為 OpenpyxlExcelClient（跨平台）。
    """

    @abstractmethod
    def read_excel(
        self,
        filepath: Path,
        sheet_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """讀取 Excel 檔案

        Args:
            filepath: Excel 檔案路徑
            sheet_name: 工作表名稱（None 表示讀取所有工作表）

        Returns:
            {
                "success": bool,
                "data": pd.DataFrame or Dict[str, pd.DataFrame],
                "error": Optional[str]
            }

        Examples:
            >>> client = get_excel_client()
            >>> result = client.read_excel(Path("data.xlsx"))
            >>> if result["success"]:
            ...     df = result["data"]
        """
        pass

    @abstractmethod
    def write_excel(
        self,
        filepath: Path,
        data: Any,
        sheet_name: Optional[str] = None,
        mode: str = "overwrite"
    ) -> Dict[str, Any]:
        """寫入 Excel 檔案

        Args:
            filepath: Excel 檔案路徑
            data: 要寫入的資料（DataFrame 或 dict of DataFrames）
            sheet_name: 工作表名稱
            mode: "overwrite" | "append" | "new_sheet"

        Returns:
            {
                "success": bool,
                "error": Optional[str]
            }

        Examples:
            >>> result = client.write_excel(
            ...     Path("output.xlsx"),
            ...     df,
            ...     mode="overwrite"
            ... )
        """
        pass

    @abstractmethod
    def apply_formatting(
        self,
        filepath: Path,
        formatting_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """套用 Excel 格式化

        Args:
            filepath: Excel 檔案路徑
            formatting_config: 格式化設定
                {
                    "auto_width": bool,
                    "freeze_panes": str,  # 例如 "A2"
                    "header_style": {
                        "font_bold": bool,
                        "fill_color": str,  # 例如 "4F81BD"
                        "font_color": str
                    },
                    "conditional_format": {
                        "range": str,  # 例如 "E2:E100"
                        "rule": str,
                        "operator": str,
                        "formula": List[str],
                        "fill_color": str
                    }
                }

        Returns:
            {
                "success": bool,
                "error": Optional[str]
            }
        """
        pass

    @abstractmethod
    def is_file_locked(self, filepath: Path) -> bool:
        """檢查檔案是否被其他程式鎖定

        使用跨平台方法（portalocker）

        Args:
            filepath: Excel 檔案路徑

        Returns:
            bool: True 表示被鎖定，False 表示未鎖定
        """
        pass

    @abstractmethod
    def close_file_safely(self, filepath: Path) -> Dict[str, Any]:
        """安全關閉檔案（如果有開啟的話）

        ⚠️ 注意：
            - OpenPyXL 實作：no-op（因為讀寫即時完成）
            - COM 實作：實際關閉 COM 物件

        Returns:
            {
                "success": bool,
                "message": str,
                "error": Optional[str]
            }
        """
        pass


def get_excel_client() -> ExcelClient:
    """工廠函式：返回 Excel 客戶端實作（OpenPyXL-only）

    ⚠️ Phase 1-1 變更：
    - 本函式永遠返回 OpenpyxlExcelClient
    - COM 實作已於 2025-11-19 完全淘汰
    - 不再支援環境變數 EXCEL_CLIENT_TYPE

    Returns:
        ExcelClient: OpenpyxlExcelClient 實例（跨平台）

    Examples:
        >>> # 取得 Excel 客戶端（永遠是 OpenPyXL）
        >>> client = get_excel_client()
        >>> result = client.read_excel(Path("data.xlsx"))
        >>> if result["success"]:
        ...     df = result["data"]

    Note:
        - OpenPyXL 支援所有平台（macOS, Linux, Windows）
        - 純 Python 實作，無需 Microsoft Office
        - 若需要 VBA/Power Query 功能，請考慮使用 Microsoft Graph API
    """
    import logging

    from utils.excel_client_openpyxl import OpenpyxlExcelClient

    logger = logging.getLogger(__name__)
    logger.info("✅ OpenPyXL-only mode (跨平台 Excel 操作)")

    return OpenpyxlExcelClient()
