"""
Mark Deprecated Functions in Analysis.py - v2
使用函數名搜索來精確定位，而不是硬編碼行號
"""

import re

# 定義要標記的函數（函數名, 遷移目標）
FUNCTIONS_TO_MARK = [
    # Upload 相關函數
    ('_read_sync_path', 'utils/config_utils.py'),
    ('get_sync_target_path', 'utils/config_utils.py'),
    ('safe_value', 'utils/data_utils.py'),
    ('make_json_serializable', 'utils/data_utils.py'),
    ('deduplicate_by_id_and_time', 'utils/data_utils.py'),
    ('ensure_excel_opened', 'utils/excel_utils.py'),
    ('apply_excel_formatting_local', 'utils/excel_utils.py'),
    ('is_file_locked', 'utils/excel_utils.py'),
    ('save_and_close_excel', 'utils/excel_utils.py'),
    ('save_analysis_files', 'services/ticket_service.py'),

    # Cluster 相關函數
    ('append_cluster_progress', 'utils/cluster_utils.py'),
    ('clean_filename', 'utils/cluster_utils.py'),
    ('load_or_create_category_json', 'services/cluster_service.py'),
    ('classify_summary_with_ai', 'services/cluster_service.py'),
    ('apply_excel_formatting_cluster', 'utils/cluster_utils.py'),
    ('cluster_excel', 'services/cluster_service.py'),
    ('cluster_excel_export', 'services/cluster_service.py'),
    ('run_gpt_summary', 'services/cluster_service.py'),
    ('write_summary_to_existing_details', 'services/cluster_service.py'),
    ('summarize_group_to_excel', 'services/cluster_service.py'),
]


def create_deprecation_marker(func_name, migrated_to):
    """創建 DEPRECATED 標記"""
    return f"""# {'=' * 70}
# ⚠️ DEPRECATED - MIGRATED TO {migrated_to}
# Function '{func_name}' has been migrated and should not be modified here
# This copy is kept for backward compatibility only
# Can be safely removed after confirming all dependencies are updated
# {'=' * 70}
"""


def find_function_definition_line(lines, func_name):
    """
    查找函數定義行

    Args:
        lines: 文件內容行列表
        func_name: 函數名

    Returns:
        函數定義行的索引（0-based），如果未找到則返回 None
    """
    # 匹配 "def function_name(" 或 "def function_name:"
    pattern = re.compile(r'^\s*def\s+' + re.escape(func_name) + r'\s*[\(:]')

    for idx, line in enumerate(lines):
        if pattern.match(line):
            return idx

    return None


def add_deprecation_markers(lines, functions_list):
    """
    在指定函數前添加 DEPRECATED 標記

    Args:
        lines: 文件內容行列表
        functions_list: 函數列表 [(func_name, migrated_to), ...]

    Returns:
        修改後的行列表
    """
    result_lines = lines[:]

    # 從後往前處理（避免行號偏移）
    for func_name, migrated_to in reversed(functions_list):
        # 查找函數定義行
        func_line_idx = find_function_definition_line(result_lines, func_name)

        if func_line_idx is None:
            print(f"  ⚠️ 未找到函數: {func_name}")
            continue

        print(f"  標記 {func_name} (line {func_line_idx + 1}) -> {migrated_to}")

        # 創建標記
        marker = create_deprecation_marker(func_name, migrated_to)

        # 在函數定義前插入標記
        result_lines.insert(func_line_idx, marker)

    return result_lines


def main():
    """主函數"""
    file_path = 'Analysis.py'

    print("讀取 Analysis.py...")
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    print(f"原始行數: {len(lines)}")

    # 備份原文件
    backup_path = 'Analysis_before_mark_v2.py.bak'
    print(f"\n創建備份: {backup_path}")
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    # 添加標記
    print(f"\n添加 DEPRECATED 標記...")
    lines = add_deprecation_markers(lines, FUNCTIONS_TO_MARK)

    print(f"處理後行數: {len(lines)}")

    # 寫入修改後的內容
    print(f"\n寫入修改: {file_path}")
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    print("\n✅ 完成！")
    print(f"   已標記 {len(FUNCTIONS_TO_MARK)} 個已遷移函數")
    print(f"   備份文件: {backup_path}")

    # 驗證語法
    print("\n驗證 Python 語法...")
    import subprocess
    result = subprocess.run(['python', '-m', 'py_compile', file_path],
                            capture_output=True, text=True)

    if result.returncode == 0:
        print("✅ 語法驗證通過！")
        return 0
    else:
        print("❌ 語法驗證失敗：")
        print(result.stderr)
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
