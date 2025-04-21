"""
Mark Deprecated Functions in Analysis.py
在已遷移的函數前添加 DEPRECATED 標記，但保留函數本身
"""

import re

# 定義要標記的函數（函數名, 起始行, 遷移目標）
FUNCTIONS_TO_MARK = {
    # Upload 相關函數
    '_read_sync_path': (155, 'utils/config_utils.py'),
    'get_sync_target_path': (222, 'utils/config_utils.py'),
    'safe_value': (303, 'utils/data_utils.py'),
    'make_json_serializable': (1927, 'utils/data_utils.py'),
    'deduplicate_by_id_and_time': (1937, 'utils/data_utils.py'),
    'ensure_excel_opened': (2013, 'utils/excel_utils.py'),
    'apply_excel_formatting_local': (2055, 'utils/excel_utils.py'),
    'is_file_locked': (2113, 'utils/excel_utils.py'),
    'save_and_close_excel': (2123, 'utils/excel_utils.py'),
    'save_analysis_files': (2158, 'services/ticket_service.py'),

    # Cluster 相關函數
    'append_cluster_progress': (521, 'utils/cluster_utils.py'),
    'clean_filename': (538, 'utils/cluster_utils.py'),
    'load_or_create_category_json': (553, 'services/cluster_service.py'),
    'classify_summary_with_ai': (567, 'services/cluster_service.py'),
    'apply_excel_formatting_cluster': (620, 'utils/cluster_utils.py'),
    'cluster_excel': (714, 'services/cluster_service.py'),
    'cluster_excel_export': (816, 'services/cluster_service.py'),
    'run_gpt_summary': (927, 'services/cluster_service.py'),
    'write_summary_to_existing_details': (956, 'services/cluster_service.py'),
    'summarize_group_to_excel': (983, 'services/cluster_service.py'),
}


def create_deprecation_marker(func_name, migrated_to):
    """
    創建 DEPRECATED 標記註解

    Args:
        func_name: 函數名稱
        migrated_to: 遷移目標位置

    Returns:
        標記字符串
    """
    marker = f"""
# {'=' * 70}
# ⚠️ DEPRECATED - MIGRATED TO {migrated_to}
# Function '{func_name}' has been migrated and should not be modified here
# This copy is kept for backward compatibility only
# Can be safely removed after confirming all dependencies are updated
# {'=' * 70}
"""
    return marker


def add_deprecation_markers(content_lines, functions_map):
    """
    在指定函數前添加 DEPRECATED 標記

    Args:
        content_lines: 文件內容行列表
        functions_map: 函數映射 {func_name: (line_num, migrated_to)}

    Returns:
        修改後的行列表
    """
    # 按照行號從大到小排序（從後往前處理，避免行號偏移）
    sorted_functions = sorted(
        functions_map.items(),
        key=lambda x: x[1][0],
        reverse=True
    )

    result_lines = content_lines[:]

    for func_name, (line_num, migrated_to) in sorted_functions:
        # 轉換為 0-based index
        insert_idx = line_num - 1

        print(f"  標記 {func_name} (line {line_num}) -> {migrated_to}")

        # 創建標記
        marker = create_deprecation_marker(func_name, migrated_to)
        marker_lines = marker.split('\n')

        # 在函數定義前插入標記
        result_lines = (
            result_lines[:insert_idx] +
            marker_lines +
            result_lines[insert_idx:]
        )

    return result_lines


def main():
    """主函數"""
    file_path = 'Analysis.py'

    print("讀取 Analysis.py...")
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    print(f"原始行數: {len(lines)}")

    # 添加標記
    print(f"\n添加 DEPRECATED 標記...")
    lines = add_deprecation_markers(lines, FUNCTIONS_TO_MARK)

    print(f"處理後行數: {len(lines)}")

    # 備份原文件
    backup_path = 'Analysis_before_mark.py.bak'
    print(f"\n創建備份: {backup_path}")
    with open(backup_path, 'w', encoding='utf-8') as f:
        with open(file_path, 'r', encoding='utf-8') as original:
            f.write(original.read())

    # 寫入修改後的內容
    print(f"寫入修改: {file_path}")
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    print("\n✅ 完成！")
    print(f"   已標記 {len(FUNCTIONS_TO_MARK)} 個已遷移函數")
    print(f"   備份文件: {backup_path}")
    print(f"   原始文件: {file_path}")

    # 驗證語法
    print("\n驗證 Python 語法...")
    import subprocess
    result = subprocess.run(['python', '-m', 'py_compile', file_path],
                            capture_output=True, text=True)

    if result.returncode == 0:
        print("✅ 語法驗證通過！")
    else:
        print("❌ 語法驗證失敗：")
        print(result.stderr)
        return 1

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
