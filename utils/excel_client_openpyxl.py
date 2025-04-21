"""OpenPyXL 實作的 Excel 客戶端（跨平台）

此模組實作 ExcelClient 介面，使用 OpenPyXL + pandas 提供跨平台的 Excel 操作能力。

特性：
- 純 Python 實作，支援所有平台
- 即時讀寫，無需維持檔案開啟狀態
- 支援格式化（字型、填充、凍結窗格、條件格式）
- 使用 portalocker 提供檔案鎖定偵測

版本：1.0
最後更新：2025-11-19
"""

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Union

import pandas as pd
import portalocker
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.utils import get_column_letter

from utils.excel_client import ExcelClient

logger = logging.getLogger(__name__)


class OpenpyxlExcelClient(ExcelClient):
    """OpenPyXL 實作的 Excel 客戶端

    此實作使用 pandas (engine='openpyxl') 進行資料讀寫，
    使用 OpenPyXL 進行格式化操作。

    所有操作都是即時的（不需要 open/close 循環）。
    """

    def __init__(self):
        """初始化 OpenPyXL 客戶端"""
        logger.debug("初始化 OpenpyxlExcelClient")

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
        """
        try:
            if not filepath.exists():
                return {
                    "success": False,
                    "data": None,
                    "error": f"檔案不存在：{filepath}"
                }

            logger.info(f"讀取 Excel 檔案：{filepath}")

            # 使用 pandas 讀取
            if sheet_name is None:
                # 讀取第一個工作表（預設行為）
                data = pd.read_excel(filepath, sheet_name=0, engine='openpyxl')
                logger.debug(f"讀取第一個工作表")
            else:
                # 讀取指定工作表
                data = pd.read_excel(filepath, sheet_name=sheet_name, engine='openpyxl')
                logger.debug(f"讀取工作表：{sheet_name}")

            return {
                "success": True,
                "data": data,
                "error": None
            }

        except Exception as e:
            logger.error(f"讀取 Excel 失敗：{e}", exc_info=True)
            return {
                "success": False,
                "data": None,
                "error": str(e)
            }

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
        """
        try:
            logger.info(f"寫入 Excel 檔案：{filepath}，模式：{mode}")

            # 確保父目錄存在
            filepath.parent.mkdir(parents=True, exist_ok=True)

            # 根據模式處理
            if mode == "overwrite":
                # 覆寫整個檔案
                if isinstance(data, pd.DataFrame):
                    data.to_excel(filepath, sheet_name=sheet_name or 'Sheet1', index=False, engine='openpyxl')
                elif isinstance(data, dict):
                    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                        for name, df in data.items():
                            df.to_excel(writer, sheet_name=name, index=False)
                else:
                    return {
                        "success": False,
                        "error": f"不支援的資料類型：{type(data)}"
                    }
                logger.debug(f"覆寫模式完成")

            elif mode == "append":
                # 附加到現有工作表
                if not filepath.exists():
                    # 檔案不存在，建立新檔案
                    return self.write_excel(filepath, data, sheet_name, mode="overwrite")

                # 讀取現有資料
                existing_df = pd.read_excel(filepath, sheet_name=sheet_name or 0, engine='openpyxl')

                # 附加新資料
                if isinstance(data, pd.DataFrame):
                    combined = pd.concat([existing_df, data], ignore_index=True)
                    combined.to_excel(filepath, sheet_name=sheet_name or 'Sheet1', index=False, engine='openpyxl')
                    logger.debug(f"附加模式完成，總行數：{len(combined)}")
                else:
                    return {
                        "success": False,
                        "error": "append 模式僅支援 DataFrame"
                    }

            elif mode == "new_sheet":
                # 新增工作表到現有檔案
                if not isinstance(data, pd.DataFrame):
                    return {
                        "success": False,
                        "error": "new_sheet 模式僅支援 DataFrame"
                    }

                if not sheet_name:
                    return {
                        "success": False,
                        "error": "new_sheet 模式需要指定 sheet_name"
                    }

                # 使用 ExcelWriter 的 append 模式
                mode_param = 'a' if filepath.exists() else 'w'
                with pd.ExcelWriter(filepath, engine='openpyxl', mode=mode_param) as writer:
                    data.to_excel(writer, sheet_name=sheet_name, index=False)
                logger.debug(f"新增工作表：{sheet_name}")

            else:
                return {
                    "success": False,
                    "error": f"不支援的模式：{mode}（支援：overwrite, append, new_sheet）"
                }

            return {
                "success": True,
                "error": None
            }

        except Exception as e:
            logger.error(f"寫入 Excel 失敗：{e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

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
                        "rule_type": str,  # "cellIs" or "formula"
                        "operator": str,  # "greaterThan", "lessThan", etc.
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
        try:
            if not filepath.exists():
                return {
                    "success": False,
                    "error": f"檔案不存在：{filepath}"
                }

            logger.info(f"套用 Excel 格式化：{filepath}")

            # 載入工作簿
            wb = load_workbook(filepath)
            ws = wb.active

            # 自動調整欄寬
            if formatting_config.get("auto_width", False):
                for column in ws.columns:
                    max_length = 0
                    column_letter = get_column_letter(column[0].column)

                    for cell in column:
                        try:
                            if cell.value:
                                max_length = max(max_length, len(str(cell.value)))
                        except:
                            pass

                    adjusted_width = min(max_length + 2, 50)  # 最大 50
                    ws.column_dimensions[column_letter].width = adjusted_width

                logger.debug("已套用自動欄寬")

            # 凍結窗格
            if freeze_panes := formatting_config.get("freeze_panes"):
                ws.freeze_panes = freeze_panes
                logger.debug(f"凍結窗格：{freeze_panes}")

            # 標題樣式
            if header_style := formatting_config.get("header_style"):
                for cell in ws[1]:  # 第一列
                    if header_style.get("font_bold"):
                        cell.font = Font(bold=True, color=header_style.get("font_color"))

                    if fill_color := header_style.get("fill_color"):
                        cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

                    # 置中對齊
                    cell.alignment = Alignment(horizontal='center', vertical='center')

                logger.debug("已套用標題樣式")

            # 條件格式
            if cond_format := formatting_config.get("conditional_format"):
                rule_type = cond_format.get("rule_type", "cellIs")
                fill_color = cond_format.get("fill_color", "FFFF00")  # 預設黃色

                fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

                if rule_type == "cellIs":
                    # CellIs 規則（例如：大於某值）
                    rule = CellIsRule(
                        operator=cond_format.get("operator", "greaterThan"),
                        formula=cond_format.get("formula", ["0"]),
                        fill=fill
                    )
                elif rule_type == "formula":
                    # 公式規則
                    rule = FormulaRule(
                        formula=cond_format.get("formula", []),
                        fill=fill
                    )
                else:
                    return {
                        "success": False,
                        "error": f"不支援的規則類型：{rule_type}"
                    }

                ws.conditional_formatting.add(cond_format.get("range", "A1"), rule)
                logger.debug(f"已套用條件格式：{cond_format.get('range')}")

            # 儲存
            wb.save(filepath)
            logger.info("格式化完成並已儲存")

            return {
                "success": True,
                "error": None
            }

        except Exception as e:
            logger.error(f"套用格式化失敗：{e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }

    def is_file_locked(self, filepath: Path) -> bool:
        """檢查檔案是否被其他程式鎖定

        使用 portalocker 進行跨平台檔案鎖定偵測。

        Args:
            filepath: Excel 檔案路徑

        Returns:
            bool: True 表示被鎖定，False 表示未鎖定
        """
        if not filepath.exists():
            logger.debug(f"檔案不存在，視為未鎖定：{filepath}")
            return False

        try:
            # 嘗試取得排他鎖（非阻塞）
            with open(filepath, 'r+b') as f:
                portalocker.lock(f, portalocker.LOCK_EX | portalocker.LOCK_NB)
                portalocker.unlock(f)

            logger.debug(f"檔案未鎖定：{filepath}")
            return False

        except portalocker.LockException:
            logger.debug(f"檔案被鎖定：{filepath}")
            return True

        except Exception as e:
            logger.warning(f"檢查檔案鎖定時發生錯誤：{e}")
            # 發生其他錯誤時，保守起見回傳 False
            return False

    def close_file_safely(self, filepath: Path) -> Dict[str, Any]:
        """安全關閉檔案（OpenPyXL 是 no-op）

        OpenPyXL 是即時讀寫，不需要明確的 open/close 循環。
        此方法保留以維持介面一致性。

        Returns:
            {
                "success": bool,
                "message": str,
                "error": Optional[str]
            }
        """
        logger.debug(f"close_file_safely 呼叫（OpenPyXL no-op）：{filepath}")

        return {
            "success": True,
            "message": "OpenPyXL 即時寫入，無需明確關閉檔案",
            "error": None
        }
