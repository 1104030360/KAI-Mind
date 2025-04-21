"""
Cluster Utilities
分群分析相關工具函數

Functions:
- clean_filename: 清理檔名中的非法字元
- append_cluster_progress: 更新分群進度
- apply_excel_formatting_cluster: 套用 cluster Excel 格式化
- apply_excel_formatting_summary: 套用 summary Excel 格式化
"""

import os
import json
import re
from openpyxl import load_workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter


def clean_filename(name):
    """
    Remove Windows invalid filename characters.

    Args:
        name: Original filename

    Returns:
        str: Cleaned filename with invalid characters replaced by underscore
    """
    # 移除 Windows 禁用字元 < > : " / \ | ? *
    return re.sub(r'[<>:"/\\|?*]', '_', str(name)).strip()


def append_cluster_progress(msg, progress, total):
    """
    Update clustering progress status to JSON file.

    Args:
        msg: Status message
        progress: Current progress count
        total: Total items to process
    """
    with open("cluster_progress.json", "w", encoding="utf-8") as f:
        json.dump({
            "progress": progress,
            "total": total,
            "status": msg
        }, f, ensure_ascii=False)


def apply_excel_formatting_cluster(path, sheet_name="ClusterDetails"):
    """
    套用 Cluster Excel 格式化：表格樣式、自動調整欄寬、批次上色

    Args:
        path: Excel file path
        sheet_name: Sheet name to format (default: "ClusterDetails")
    """
    wb = load_workbook(path)
    ws = wb[sheet_name]
    new_ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

    # 📊 建立表格樣式（已存在就只更新範圍，不要重複加）
    table_name = "ClusterTable"
    if table_name in ws.tables:
        ws.tables[table_name].ref = new_ref
    else:
        table = Table(displayName=table_name, ref=new_ref)
        style = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
        table.tableStyleInfo = style
        ws.add_table(table)

    # 📐 自動調整欄寬
    for i in range(1, ws.max_column + 1):
        max_width = 1
        for j in range(1, ws.max_row + 1):
            val = ws.cell(row=j, column=i).value
            if isinstance(val, (int, float)):
                width = len(str(format(val, ',')))
            else:
                width = len(str(val or "").encode('utf-8'))
            max_width = max(max_width, width)
        ws.column_dimensions[get_column_letter(i)].width = min(max_width, 20) + 2

    # 🎨 依 analysisTime 批次上色
    header = [ws.cell(row=1, column=col).value for col in range(1, ws.max_column+1)]
    try:
        col_idx = header.index('analysisTime') + 1  # openpyxl 為 1-based
    except ValueError:
        print("❌ 沒有找到 analysisTime 欄位，跳過分批上色")
        wb.save(path)
        print("🎨 表格樣式與欄寬已自動調整")
        return

    fills = [
        PatternFill(start_color='d9ffd9', end_color='d9ffd9', fill_type='solid'),  # 淺色
        PatternFill(start_color='DAEBFF', end_color='DAEBFF', fill_type='solid'),  # 深色
    ]

    current_time = None
    current_fill_idx = 0

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        time_value = row[col_idx-1].value
        if time_value != current_time:
            current_fill_idx = 1 - current_fill_idx
            current_time = time_value
        for cell in row:
            cell.fill = fills[current_fill_idx]

    wb.save(path)
    print("🎨 表格樣式與欄寬已自動調整，並依批次上色")


def apply_excel_formatting_summary(path, sheet_name="Summary"):
    """
    套用 Summary Excel 格式化：表格樣式、自動調整欄寬

    Args:
        path: Excel file path
        sheet_name: Sheet name to format (default: "Summary")
    """
    wb = load_workbook(path)
    ws = wb[sheet_name]
    new_ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

    # 檢查有無 SummaryTable
    table_name = "SummaryTable"
    if table_name in ws.tables:
        # 有的話直接更新 ref（resize Table 區間，避免報 Table exists）
        ws.tables[table_name].ref = new_ref
    else:
        # 沒有才新建
        table = Table(displayName=table_name, ref=new_ref)
        style = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
        table.tableStyleInfo = style
        ws.add_table(table)

    # 📐 自動調整欄寬（全部欄位）
    for i in range(1, ws.max_column + 1):
        max_width = 1
        for j in range(1, ws.max_row + 1):
            val = ws.cell(row=j, column=i).value
            if isinstance(val, (int, float)):
                width = len(str(format(val, ',')))
            else:
                width = len(str(val or "").encode('utf-8'))
            max_width = max(max_width, width)
        ws.column_dimensions[get_column_letter(i)].width = min(max_width, 24) + 2

    wb.save(path)
    print("🎨 Summary 表格樣式與欄寬已自動調整")
