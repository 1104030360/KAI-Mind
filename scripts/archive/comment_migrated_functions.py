"""
Comment Out Migrated Functions in Analysis.py
註解 Analysis.py 中已遷移的函數
"""

import re

# 定義要註解的函數（函數名, 起始行, 結束行, 遷移目標）
FUNCTIONS_TO_COMMENT = {
    # Upload 相關函數
    'safe_value': (303, 314, 'utils/data_utils.py'),  # 已處理
    'get_sync_target_path': (222, 223, 'utils/config_utils.py'),
    '_read_sync_path': (155, 171, 'utils/config_utils.py'),
    'make_json_serializable': (1927, 1934, 'utils/data_utils.py'),
    'deduplicate_by_id_and_time': (1937, 1951, 'utils/data_utils.py'),
    'is_file_locked': (2113, 2121, 'utils/excel_utils.py'),
    'save_and_close_excel': (2123, 2155, 'utils/excel_utils.py'),
    'ensure_excel_opened': (2013, 2048, 'utils/excel_utils.py'),
    'apply_excel_formatting_local': (2055, 2111, 'utils/excel_utils.py'),
    'save_analysis_files': (2158, 2283, 'services/ticket_service.py'),

    # Cluster 相關函數
    'append_cluster_progress': (521, 535, 'utils/cluster_utils.py'),
    'clean_filename': (538, 549, 'utils/cluster_utils.py'),
    'load_or_create_category_json': (553, 562, 'services/cluster_service.py'),
    'classify_summary_with_ai': (567, 620, 'services/cluster_service.py'),
    'apply_excel_formatting_cluster': (620, 712, 'utils/cluster_utils.py'),
    'cluster_excel': (714, 812, 'services/cluster_service.py'),
    'cluster_excel_export': (816, 922, 'services/cluster_service.py'),
    'run_gpt_summary': (927, 952, 'services/cluster_service.py'),
    'write_summary_to_existing_details': (956, 979, 'services/cluster_service.py'),
    'summarize_group_to_excel': (983, 1064, 'services/cluster_service.py')
}


def comment_function_block(content_lines, func_name,
                           start_line, end_line, migrated_to):
    """
    註解指定範圍的程式碼

    Args:
        content_lines: 文件內容行列表
        func_name: 函數名稱
        start_line: 起始行（1-based）
        end_line: 結束行（1-based）
        migrated_to: 遷移目標位置

    Returns:
        修改後的行列表
    """
    # 轉換為 0-based index
    start_idx = start_line - 1
    end_idx = end_line  # 因為 range 不包含結束點

    # 創建註解標記
    header = f"# ==================== MIGRATED TO {migrated_to} ====================\n"
    header += f"# Function '{func_name}' has been migrated\n"
    header += f"# Can be safely removed after testing (lines {start_line}-{end_line})\n"

    # 註解該範圍的每一行
    commented_lines = []
    for i in range(start_idx, min(end_idx, len(content_lines))):
        line = content_lines[i]
        # 如果行已經是註解，保持原樣
        if line.strip().startswith('#'):
            commented_lines.append(line)
        # 如果是空行，保持原樣
        elif line.strip() == '':
            commented_lines.append(line)
        # 否則在開頭添加 #
        else:
            commented_lines.append('# ' + line)

    footer = "# " + "=" * 70 + "\n\n"

    # 組合結果
    result = (
        content_lines[:start_idx] +
        [header] +
        commented_lines +
        [footer] +
        content_lines[end_idx:]
    )

    return result


def main():
    """主函數"""
    file_path = 'Analysis.py'

    print("讀取 Analysis.py...")
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    print(f"原始行數: {len(lines)}")

    # 按照行號從大到小排序（從後往前處理，避免行號偏移）
    sorted_functions = sorted(
        FUNCTIONS_TO_COMMENT.items(),
        key=lambda x: x[1][0],
        reverse=True
    )

    # 逐個註解函數
    for func_name, (start, end, target) in sorted_functions:
        # 跳過已經處理的 safe_value
        if func_name == 'safe_value':
            print(f"  跳過 {func_name} (已手動處理)")
            continue

        print(f"  註解 {func_name} (lines {start}-{end}) -> {target}")
        lines = comment_function_block(lines, func_name, start, end, target)

    print(f"處理後行數: {len(lines)}")

    # 備份原文件
    backup_path = 'Analysis_before_comment.py.bak'
    print(f"\n創建備份: {backup_path}")
    with open(backup_path, 'w', encoding='utf-8') as f:
        # 讀取當前的 Analysis.py（包含已手動註解的 safe_value）
        with open(file_path, 'r', encoding='utf-8') as original:
            f.write(original.read())

    # 寫入修改後的內容
    print(f"寫入修改: {file_path}")
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    print("\n✅ 完成！")
    print(f"   已註解 {len(sorted_functions) - 1} 個函數")  # -1 因為跳過了 safe_value
    print(f"   備份文件: {backup_path}")
    print(f"   原始文件: {file_path}")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
