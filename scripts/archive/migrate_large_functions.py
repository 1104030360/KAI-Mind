"""
自動遷移 Analysis.py 中的大型函數到適當的模組
"""

import re
import os

# 定義函數的目標位置
FUNCTION_TARGETS = {
    # Cluster 相關 → services/cluster_service.py
    'cluster_excel_export': ('services/cluster_service.py', 'ClusterService', '_cluster_excel_export'),
    'classify_summary_with_ai': ('services/cluster_service.py', 'ClusterService', '_classify_summary_with_ai'),
    'apply_excel_formatting_summary': ('utils/cluster_utils.py', None, 'apply_excel_formatting_summary'),
    'write_summary_to_existing_details': ('services/cluster_service.py', 'ClusterService', '_write_summary_to_existing_details'),
    'list_summary_files': ('services/cluster_service.py', 'ClusterService', 'list_summary_files'),

    # Excel 工具 → utils/excel_utils.py
    'apply_excel_formatting_local': ('utils/excel_utils.py', None, 'apply_excel_formatting_local'),
    'ensure_excel_opened_forClustered': ('utils/excel_utils.py', None, 'ensure_excel_opened_for_clustered'),
    'save_and_close_excel': ('utils/excel_utils.py', None, 'save_and_close_excel'),
    'close_excel_if_open': ('utils/excel_utils.py', None, 'close_excel_if_open'),

    # 工具函數 → utils/file_utils.py
    'clear_folder': ('utils/file_utils.py', None, 'clear_folder'),
    'list_clustered_files': ('utils/file_utils.py', None, 'list_clustered_files'),

    # 配置相關 → utils/config_utils.py
    '_validate_path_writable': ('utils/config_utils.py', None, 'validate_path_writable'),
    'get_custom_export_dir': ('utils/config_utils.py', None, 'get_custom_export_dir'),

    # 風險評分 → services/risk_service.py
    'get_risk_level': ('services/risk_service.py', 'RiskService', 'get_risk_level'),
}


def check_if_exists(target_file, func_name):
    """檢查函數是否已存在於目標文件"""
    if not os.path.exists(target_file):
        return False

    with open(target_file, 'r', encoding='utf-8') as f:
        content = f.read()
        return f'def {func_name}(' in content


def main():
    print("=" * 70)
    print("檢查哪些函數已遷移，哪些待遷移")
    print("=" * 70)

    migrated = []
    need_migrate = []

    for func_name, (target_file, class_name,
                    new_name) in FUNCTION_TARGETS.items():
        exists = check_if_exists(target_file, new_name)
        if exists:
            migrated.append((func_name, target_file))
        else:
            need_migrate.append((func_name, target_file, new_name))

    print(f"\n✅ 已遷移: {len(migrated)} 個")
    for func, target in migrated:
        print(f"  - {func} → {target}")

    print(f"\n⚠️  待遷移: {len(need_migrate)} 個")
    for func, target, new_name in need_migrate:
        print(f"  - {func} → {target} (as {new_name})")

    # 計算如果遷移這些函數可以減少多少行
    with open('Analysis.py', 'r') as f:
        lines = f.readlines()

    total_lines_to_remove = 0
    for func_name, _, _ in need_migrate:
        # 找函數大小
        for i, line in enumerate(lines):
            if re.match(rf'^\s*def\s+{re.escape(func_name)}\s*\(', line):
                indent = len(line) - len(line.lstrip())
                j = i + 1
                while j < len(lines):
                    curr = lines[j]
                    if curr.strip():
                        curr_indent = len(curr) - len(curr.lstrip())
                        if curr_indent <= indent and not curr.strip().startswith('#'):
                            break
                    j += 1
                size = j - i
                total_lines_to_remove += size
                break

    print(f"\n如果遷移這些函數:")
    print(f"  當前: 2157 行")
    print(f"  可減少: ~{total_lines_to_remove} 行")
    print(f"  預計剩餘: ~{2157 - total_lines_to_remove} 行")


if __name__ == "__main__":
    main()
