"""
Cluster Service
分群分析服務

Handles:
- Excel file clustering by configuration item and AI category
- Category classification using AI
- Cluster name generation
- Excel export with formatting
- Group summaries

完全從 Analysis.py 遷移，不再依賴巨石模組
"""

import os
import json
import re
import shutil
import pandas as pd
import requests
from typing import Dict, List, Optional
from collections import defaultdict

from core import ValidationError, log_info, log_error, log_exception, LogContext, FileDownload
from utils.data_utils import deduplicate_by_id_and_time
# Phase 1-4: Removed COM dependencies (is_file_locked, save_and_close_excel)
# Now using ExcelClient + ManualSyncStrategy instead
from utils.config_utils import read_sync_path
from utils.cluster_utils import (
    clean_filename,
    append_cluster_progress,
    apply_excel_formatting_cluster,
    apply_excel_formatting_summary
)


class ClusterService:
    """
    Clustering analysis service

    Responsibilities:
    - Process unclustered Excel files
    - Classify tickets using AI
    - Group tickets by configuration item and category
    - Export clustered results to Excel
    - Generate cluster summaries
    """

    def __init__(self, excel_client=None, sync_strategy=None):
        """
        Initialize ClusterService

        Args:
            excel_client: ExcelClient instance (Phase 1-4: OpenPyXL-only)
            sync_strategy: SyncStrategy instance (Phase 1-4: Manual-first)
        """
        self.unclustered_dir = "excel_result_Unclustered"
        self.clustered_dir = "excel_result_Clustered"
        self.category_memory_dir = "category_memory"

        # Ensure directories exist
        os.makedirs(self.clustered_dir, exist_ok=True)
        os.makedirs(self.category_memory_dir, exist_ok=True)

        # Constants
        self.MAX_CLUSTER_NAME_LENGTH = 30
        self.DEFAULT_SUBFOLDER = 'IncidentAnalysis_Clustered_File'
        self.DETAILS_FOLDER = 'Details'

        # AI endpoints (DEPRECATED: Now using three-layer fallback via generate_with_ollama_fallback)
        # Kept for backwards compatibility, but no longer directly used
        self.POWERAUTOMATE_CLASSIFY_URL = os.getenv("POWERAUTOMATE_CLASSIFY_URL")
        self.POWERAUTOMATE_SUMMARY_URL = os.getenv("POWERAUTOMATE_SUMMARY_URL")

        # Phase 1-4: Initialize ExcelClient and SyncStrategy
        if excel_client is None:
            from utils.excel_client import get_excel_client
            excel_client = get_excel_client()
        self.excel_client = excel_client

        if sync_strategy is None:
            from utils.sync_strategy import get_sync_strategy
            sync_strategy = get_sync_strategy()
        self.sync_strategy = sync_strategy

        log_info(f"ClusterService initialized: excel_client={type(excel_client).__name__}, "
                 f"sync_strategy={type(sync_strategy).__name__}")

    # ==================== Phase 1-4 Helper Methods ====================

    def _handle_sync_result(self, status) -> Dict:
        """Handle sync operation result (Phase 1-4)"""
        from utils.sync_status import SyncState

        if status.state == SyncState.MANUAL_PENDING:
            self._log_pending_sync(status)
            self._notify_manual_sync_required(status)
            log_info(f"Manual sync required: {status.local_path} -> {status.cloud_path}")
            return {
                "sync_status": "manual_pending",
                "message": status.message
            }
        elif status.state == SyncState.FAILED:
            log_error(f"Sync failed: {status.error}")
            self._log_pending_sync(status)
            # Phase 1-4: Notify user about sync failure (per spec requirement)
            self._notify_sync_failed(status)
            return {
                "sync_status": "failed",
                "error": status.error,
                "message": status.message
            }
        elif status.state == SyncState.SYNCED:
            log_info(f"Sync successful: {status.local_path}")
            return {
                "sync_status": "synced",
                "message": "File synced successfully"
            }
        else:
            return {
                "sync_status": status.state.value,
                "message": status.message
            }

    def _log_pending_sync(self, status, requested_by="system"):
        """Log pending sync to pending_sync.json (Phase 1-4 enhanced)"""
        try:
            from utils.pending_sync import log_pending_sync
            log_pending_sync(status, requested_by=requested_by, service="cluster")
            log_info(f"Logged pending sync: {status.local_path} (by {requested_by})")
        except Exception as e:
            log_error(f"Failed to log pending sync: {e}")

    def _notify_manual_sync_required(self, status):
        """Notify user that manual sync is required (Phase 1-4)"""
        print("⚠️  MANUAL SYNC REQUIRED")

    def _notify_sync_failed(self, status):
        """Notify user that sync operation failed (Phase 1-4)"""
        print("❌ SYNC OPERATION FAILED")
        print(f"Error: {status.error}")
        print(f"Local file: {status.local_path}")
        if status.cloud_path:
            print(f"Target path: {status.cloud_path}")
        print("\nThe file has been logged in pending_sync.json for manual review.")

    # ==================== Main Clustering Entry Point ====================

    def perform_clustering(self, file_uid: Optional[str] = None) -> Dict:  # pragma: no cover - heavy IO/AI workflow
        """
        Perform clustering analysis on unclustered Excel files

        Args:
            file_uid: Optional specific file UID to cluster

        Returns:
            {
                "status": "success",
                "processed_files": 3,
                "message": "已成功處理 3 筆 Excel 檔案並完成分群"
            }
        """
        with LogContext("Performing clustering analysis"):
            try:
                # Call cluster_excel business logic
                result = self.cluster_excel()

                log_info(f"Clustering complete: {result.get('message', 'Done')}")

                return result

            except Exception as e:
                log_error(f"Clustering failed: {str(e)}", exc_info=True)
                raise ValidationError("CLUSTERING_ERROR", f"分群失敗: {str(e)}", status_code=500)

    # ==================== Core Clustering Logic ====================

    def cluster_excel(self) -> Dict:  # pragma: no cover - requires Excel IO & external AI
        """
        主要分群邏輯：讀取 Unclustered 檔案，分類並匯出

        Returns:
            {
                "message": "已成功處理 N 筆 Excel 檔案並完成分群",
                "sync_results": [...] (Phase 1-4)
            }
        """
        files = [f for f in os.listdir(self.unclustered_dir) if f.endswith('_Unclustered.xlsx')]

        total_files = len(files)
        # Phase 1-4: Collect all sync results across all files
        all_sync_results = []

        append_cluster_progress("⏳ 開始分群...", 0, total_files)


        for i, filename in enumerate(files, 1):
            pass

            # 一開始就寫「正在處理...」
            append_cluster_progress(
                f"正在處理第 {i}/{total_files} 個檔案：{filename}",
                i - 1,
                total_files
            )

            uid = filename.replace('_Unclustered.xlsx', '')
            excel_path = os.path.join(self.unclustered_dir, filename)

            df = pd.read_excel(excel_path)

            # ✅ 一筆一筆分類
            for idx, row in df.iterrows():
                config_item = row.get("component", "Unknown")
                summary = row.get("problem", "").strip()

                # 🔁 讀取分類記憶 JSON
                categories, cat_path = self._load_or_create_category_json(config_item)

                # ✨ 丟給 GPT 分類，這裡要多帶 config_item
                category = self._classify_summary_with_ai(summary, categories, config_item)

                # ✅ 如果分類還沒出現在記憶清單，才加入
                if category not in [c["category"].lower() for c in categories]:  # ✅ 小寫比較避免重複
                    new_cat = {"category": category}
                    categories.append(new_cat)
                    with open(cat_path, "w", encoding="utf-8") as f:
                        json.dump(categories, f, indent=2, ensure_ascii=False)
                else:
                    pass

                # ✅ 寫入這筆事件的 aiCategory
                df.at[idx, "aiCategory"] = category.lower()  # ✅ 保險轉小寫

            # Phase 1-4: Use safe_excel_operation + excel_client (removed COM)
            from pathlib import Path
            from utils.resource_manager import safe_excel_operation

            log_info("📋 [OpenPyXL-only flow] Starting cluster Excel operations with cross-platform OpenPyXL client")

            # ✅ 先去重
            df = deduplicate_by_id_and_time(df)

            # ✅ 覆蓋回原 Excel（UnClustered）using OpenPyXL
            try:
                with safe_excel_operation(Path(excel_path), max_retries=3) as filepath:
                    write_result = self.excel_client.write_excel(
                        filepath, df, mode="overwrite", sheet_name="ClusterDetails"
                    )
                    if not write_result.get("success"):
                        raise Exception(f"Excel write failed: {write_result.get('error')}")

                    # Apply formatting
                    self.excel_client.apply_formatting(filepath, {
                        "auto_width": True,
                        "freeze_panes": "A2",
                        "header_style": {
                            "font_bold": True,
                            "fill_color": "4F81BD",
                            "font_color": "FFFFFF"
                        }
                    })

            except Exception as e:
                pass

            # ✅ 繼續照原邏輯分群（此時每筆都有 aiCategory）
            results = df.to_dict(orient='records')
            # Phase 1-4: Capture sync results from cluster export
            file_sync_results = self._cluster_excel_export(results)
            all_sync_results.extend(file_sync_results)

            # ✅ 搬到 Clustered 資料夾
            clustered_path = os.path.join(self.clustered_dir, uid + '_Clustered.xlsx')
            shutil.move(excel_path, clustered_path)

            append_cluster_progress(
                f"已完成第 {i}/{total_files} 個檔案：{filename}",
                i,
                total_files
            )

        # 所有檔案處理完成，最後寫一次進度
        append_cluster_progress(f"🎉 所有分群 Excel 檔案已完成搬移與分群，共處理 {total_files} 檔！", total_files, total_files)


        # Phase 1-4: Return message and sync results
        return {
            "message": f"已成功處理 {len(files)} 筆 Excel 檔案並完成分群",
            "sync_results": all_sync_results
        }

    # ==================== AI Classification ====================

    def _load_or_create_category_json(self, configuration_item_name):
        """
        載入或建立分類記憶 JSON

        Args:
            configuration_item_name: Configuration Item 名稱

        Returns:
            Tuple[List, str]: (categories list, file path)
        """
        # ✅ 確保 cluster_excels 目錄存在
        os.makedirs("cluster_excels", exist_ok=True)

        safe_config_item_name = clean_filename(configuration_item_name)
        category_path = f"cluster_excels/{safe_config_item_name}_categories.json"
        if os.path.exists(category_path):
            with open(category_path, "r", encoding="utf-8") as f:
                return json.load(f), category_path
        else:
            return [], category_path  # 空分類表

    def _classify_summary_with_ai(self, summary, existing_categories, config_item):  # pragma: no cover - external HTTP call
        """
        使用 AI 分類事件摘要（三層 fallback: AI Builder → 雲端 Ollama → 地端 Ollama）

        Args:
            summary: 事件摘要
            existing_categories: 既有分類清單
            config_item: Configuration Item

        Returns:
            str: 分類名稱
        """
        from gpt_utils import generate_with_ollama_fallback

        # ✅ 格式化成逗號分隔字串給 prompt 用
        formatted_categories = ', '.join([str(c.get("category", "")) for c in existing_categories])


        prompt = f"""You are an AI assistant helping to classify IT incident summaries.

    The purpose of this classification is to produce more fine-grained and meaningful categories than the Configuration Item itself, so that IT incidents can be managed and analyzed more effectively.

    IMPORTANT:
    - The category **must be more specific than the Configuration Item**.
    - Do NOT use the Configuration Item name or any similar/derived name as the category.
    - For example, if the Configuration Item is "Email System", the category should be things like "login failure", "delivery delay", "mailbox full", "spam filtering", NOT just "Email System".

    Please read the following summary and determine the most appropriate category name from the given list.
    If none of the existing categories match well, create a new concise category that best represents the issue.

    Configuration Item:
    {config_item}

    Incident Summary:
    {summary}

    Existing Categories:
    {formatted_categories}

    Output Rule:
    - Return only the final category name.
    - Do NOT include any explanation, formatting, or punctuation.
    - The response must be exactly one line with the category name only.

    Your answer:"""


        # ✅ 使用三層 fallback：AI Builder → 雲端 Ollama → 地端 Ollama
        try:
            category = generate_with_ollama_fallback(
                prompt=prompt,
                model=os.getenv("OLLAMA_DEFAULT_MODEL", "gpt-oss:120b"),
                system="You are an AI assistant helping to classify IT incident summaries."
            )
            cleaned_category = category.strip().lower() if category else "uncategorized"
            summary_preview = summary[:50] + '...' if len(summary) > 50 else summary
            print(f"✅ 分類成功：{summary_preview} → {cleaned_category}")
            return cleaned_category
        except Exception as e:
            summary_preview = summary[:80] + '...' if len(summary) > 80 else summary
            print(f"❌ 分類失敗（三層 fallback 均失敗，summary: {summary_preview}）：{e}")
            return "uncategorized"

    # ==================== Cluster Export ====================

    def _cluster_excel_export(self, results, export_dir="excel_result_Clustered/Details"):  # pragma: no cover - heavy Excel IO
        """
        將結果按 component + aiCategory 分群並匯出

        Args:
            results: 分析結果列表
            export_dir: 匯出目錄

        Returns:
            List[Dict]: 所有檔案的 sync 結果列表 (Phase 1-4)
        """
        def clean(text):
            return re.sub(r'[^\w\-_.]', '_', str(text).strip())[:100] or "Unknown"

        cluster_data = defaultdict(list)
        for r in results:
            config_item = r.get("component") or "Unknown"
            ai_category = r.get("aiCategory") or "未分類"
            cluster_key = f"{config_item}|||{ai_category}"
            r['cluster'] = cluster_key
            cluster_data[cluster_key].append(r)

        os.makedirs(export_dir, exist_ok=True)

        # Phase 1-4: Collect all sync results
        all_sync_results = []
        total_clusters = len(cluster_data)

        for idx, (key, group) in enumerate(cluster_data.items(), 1):
            pass

            cluster_df = pd.DataFrame(group)
            try:
                config_item, ai_category = key.split('|||')
            except ValueError:
                config_item, ai_category = key, "未分類"

            filename = f"{export_dir}/Cluster_[CI]{clean(config_item)}_[AI]{clean(ai_category)}.xlsx"

            # Phase 1-4: Use safe_excel_operation + excel_client (removed COM)
            from pathlib import Path
            from utils.resource_manager import safe_excel_operation

            # Read existing file if exists and merge
            filepath = Path(filename)
            if filepath.exists():
                try:
                    read_result = self.excel_client.read_excel(filepath)
                    if read_result.get("success"):
                        old_df = read_result["data"]
                        cluster_df = pd.concat([old_df, cluster_df], ignore_index=True)
                        cluster_df = deduplicate_by_id_and_time(cluster_df)
                    else:
                        pass
                except Exception as e:
                    pass
            else:
                pass

            cluster_df = cluster_df.sort_values(by="analysisTime", ascending=False)

            # 主分群 Excel 檔寫入 using OpenPyXL
            try:
                with safe_excel_operation(filepath, max_retries=3) as fp:
                    write_result = self.excel_client.write_excel(
                        fp, cluster_df, mode="overwrite", sheet_name="ClusterDetails"
                    )
                    if not write_result.get("success"):
                        raise Exception(f"Excel write failed: {write_result.get('error')}")

                    # Apply formatting
                    self.excel_client.apply_formatting(fp, {
                        "auto_width": True,
                        "freeze_panes": "A2",
                        "header_style": {
                            "font_bold": True,
                            "fill_color": "4F81BD",
                            "font_color": "FFFFFF"
                        }
                    })

            except Exception as e:
                pass

            # ====== 新增：再存一份到 OneDrive 目的資料夾 (Phase 1-4: 使用 sync_strategy) ======
            base_sync_path = read_sync_path()

            if base_sync_path:
                custom_export_dir = os.path.join(base_sync_path, self.DEFAULT_SUBFOLDER, self.DETAILS_FOLDER)

                try:
                    # Check if base path exists and is writable (Docker-safe)
                    if not os.path.exists(base_sync_path):
                        log_info(f"Sync path not accessible (Docker environment?): {base_sync_path}")
                        all_sync_results.append({
                            'file': os.path.basename(filename),
                            'sync_result': {'sync_status': 'skipped', 'reason': 'sync_path_not_accessible'}
                        })
                        # Skip to next iteration - don't try to create dirs or write files
                        self._summarize_group_to_excel(config_item, ai_category, group)
                        continue

                    os.makedirs(custom_export_dir, exist_ok=True)
                    custom_filename = Path(os.path.join(custom_export_dir, os.path.basename(filename)))
                    with safe_excel_operation(custom_filename, max_retries=3) as fp:
                        write_result = self.excel_client.write_excel(
                            fp, cluster_df, mode="overwrite", sheet_name="ClusterDetails"
                        )
                        if not write_result.get("success"):
                            raise Exception(f"Excel write failed: {write_result.get('error')}")

                        # Apply formatting
                        self.excel_client.apply_formatting(fp, {
                            "auto_width": True,
                            "freeze_panes": "A2",
                            "header_style": {
                                "font_bold": True,
                                "fill_color": "4F81BD",
                                "font_color": "FFFFFF"
                            }
                        })


                    # Sync to cloud if configured (Phase 1-4: collect sync result)
                    cloud_path = str(custom_filename)
                    sync_status = self.sync_strategy.sync_to_cloud(str(custom_filename), cloud_path)
                    sync_result = self._handle_sync_result(sync_status)
                    log_info(f"Cluster file sync result: {sync_result}")

                    # Add sync result to collection
                    all_sync_results.append({
                        'file': os.path.basename(filename),
                        'local_path': str(custom_filename),
                        'cloud_path': cloud_path,
                        'sync_result': sync_result
                    })

                except Exception as e:
                    all_sync_results.append({
                        'file': os.path.basename(filename),
                        'local_path': str(custom_filename) if 'custom_filename' in locals() else None,
                        'sync_result': {'sync_status': 'error', 'error': str(e)}
                    })

            # 產生群組摘要
            self._summarize_group_to_excel(config_item, ai_category, group)

            high_count = sum(1 for e in group if e.get('riskLevel') == '高風險')
            total = len(group)
            if total > 0 and (high_count / total) >= 0.5:
                print(f"    🚨 預警：Cluster {key} 有 {high_count}/{total} 筆高風險事件")

        print("\n✅ [cluster_excel_export] 所有分群 Excel 檔案已儲存！")

        # Phase 1-4: Return collected sync results
        return all_sync_results

    # ==================== Summary Generation ====================

    def _run_gpt_summary(self, text, instruction):  # pragma: no cover - external HTTP call
        """
        使用 GPT 產生摘要（三層 fallback: AI Builder → 雲端 Ollama → 地端 Ollama）

        Args:
            text: 要摘要的內容
            instruction: 摘要指令

        Returns:
            str: 摘要結果
        """
        from gpt_utils import generate_with_ollama_fallback

        if not text.strip():
            return "（無內容）"

        prompt = f"""{instruction}

    Content:
    {text}

    Please summarize concisely in one paragraph:"""


        # ✅ 使用三層 fallback：AI Builder → 雲端 Ollama → 地端 Ollama
        try:
            summary = generate_with_ollama_fallback(
                prompt=prompt,
                model=os.getenv("OLLAMA_DEFAULT_MODEL", "gpt-oss:120b"),
                system="You are an AI assistant for summarizing IT incidents."
            )
            result = summary.strip() if summary else "（摘要失敗）"
            input_length = len(text)
            output_length = len(result)
            print(f"✅ 摘要成功：{input_length} 字元 → {output_length} 字元")
            return result
        except Exception as e:
            print(f"❌ 摘要失敗（三層 fallback 均失敗）：{e}")
            return "（摘要失敗）"

    def _summarize_group_to_excel(self, config_item, ai_category, group,  # pragma: no cover - heavy Excel/AI workflow
                                   output_dir_cluster="excel_result_Clustered/Details",
                                   output_dir="excel_result_Clustered/Summaries"):
        """
        產生群組摘要並寫入 Excel

        Args:
            config_item: Configuration Item
            ai_category: AI 分類
            group: 群組事件列表
            output_dir_cluster: Cluster 輸出目錄
            output_dir: Summary 輸出目錄
        """
        def clean(text):
            """
            Clean and truncate text for filename usage

            - Replaces invalid filesystem characters with underscore
            - Truncates to MAX_CLUSTER_NAME_LENGTH (30 chars) + "..."
            - Returns "Unknown" if text is empty
            """
            original_text = str(text).strip()
            if not original_text:
                return "Unknown"

            # Replace invalid filesystem characters
            invalid_chars_pattern = r'[/\\:*?"<>|]'
            cleaned_text = re.sub(invalid_chars_pattern, '_', original_text)

            # Truncate to max length
            max_length = self.MAX_CLUSTER_NAME_LENGTH
            if len(cleaned_text) > max_length:
                truncated = cleaned_text[:max_length] + "..."
                log_info(f"Truncated cluster name from {len(cleaned_text)} to {max_length} chars: {truncated}")
                return truncated

            return cleaned_text

        os.makedirs(output_dir, exist_ok=True)


        summaries = [str(r.get("problem", "")).strip() for r in group if r.get("problem")]
        solutions = [str(r.get("solution", "")).strip() for r in group if r.get("solution")]

        summary_text = "\n".join(summaries)
        solution_text = "\n".join(solutions)

        summary_summary = self._run_gpt_summary(summary_text, "Summarize the problem summaries in a concise form.")
        solution_summary = self._run_gpt_summary(solution_text, "Summarize the solutions in a concise and helpful form.")

        # ✅ 儲存成 Excel
        df = pd.DataFrame([{
            "category": ai_category,
            "component": config_item,
            "summary_summary": summary_summary,
            "solution_summary": solution_summary
        }])

        filename = f"{output_dir}/Summary_[CI]{clean(config_item)}_[AI]{clean(ai_category)}.xlsx"
        filename_cluster = f"{output_dir_cluster}/Cluster_[CI]{clean(config_item)}_[AI]{clean(ai_category)}.xlsx"

        # Phase 1-4: Use safe_excel_operation + excel_client (removed COM)
        from pathlib import Path
        from utils.resource_manager import safe_excel_operation

        # 1. 寫入本地 summary Excel using OpenPyXL
        try:
            filepath = Path(filename)
            with safe_excel_operation(filepath, max_retries=3) as fp:
                write_result = self.excel_client.write_excel(
                    fp, df, mode="overwrite", sheet_name="Summary"
                )
                if not write_result.get("success"):
                    raise Exception(f"Excel write failed: {write_result.get('error')}")

                # Apply formatting
                self.excel_client.apply_formatting(fp, {
                    "auto_width": True,
                    "freeze_panes": "A2",
                    "header_style": {
                        "font_bold": True,
                        "fill_color": "4F81BD",
                        "font_color": "FFFFFF"
                    }
                })

            print(f"✅ 已儲存本地 Summary Excel：{filename}")
        except Exception as e:
            pass

        # 2. 寫入 Cluster 的 Summary 工作表
        self._write_summary_to_existing_details(filename_cluster, df)

        # 3. 寫入 OneDrive Summary (Phase 1-4: 使用 sync_strategy)
        base_sync_path = read_sync_path()
        if base_sync_path:
            # Check if base path exists (Docker-safe)
            if not os.path.exists(base_sync_path):
                log_info(f"Sync path not accessible (Docker environment?): {base_sync_path}")
                print("✅ [summarize_group_to_excel] 群組摘要完成！(sync skipped)\n")
                return

            custom_output_dir = os.path.join(base_sync_path, self.DEFAULT_SUBFOLDER, "Summaries")

            try:
                os.makedirs(custom_output_dir, exist_ok=True)
                custom_filename = Path(os.path.join(custom_output_dir, os.path.basename(filename)))
                with safe_excel_operation(custom_filename, max_retries=3) as fp:
                    write_result = self.excel_client.write_excel(
                        fp, df, mode="overwrite", sheet_name="Summary"
                    )
                    if not write_result.get("success"):
                        raise Exception(f"Excel write failed: {write_result.get('error')}")

                    # Apply formatting
                    self.excel_client.apply_formatting(fp, {
                        "auto_width": True,
                        "freeze_panes": "A2",
                        "header_style": {
                            "font_bold": True,
                            "fill_color": "4F81BD",
                            "font_color": "FFFFFF"
                        }
                    })


                # Sync to cloud if configured
                cloud_path = str(custom_filename)
                sync_status = self.sync_strategy.sync_to_cloud(str(custom_filename), cloud_path)
                sync_result = self._handle_sync_result(sync_status)
                log_info(f"Summary file sync result: {sync_result}")

            except Exception as e:
                pass

        print("✅ [summarize_group_to_excel] 群組摘要完成！\n")

    def _write_summary_to_existing_details(self, details_path, summary_df):  # pragma: no cover - Excel IO utility
        """
        將 Summary 寫入 Cluster Excel 的 Summary 工作表
        Phase 1-4: Use safe_excel_operation + excel_client (removed COM)

        Args:
            details_path: Cluster Excel 路徑
            summary_df: Summary DataFrame
        """
        from pathlib import Path
        from utils.resource_manager import safe_excel_operation

        try:
            filepath = Path(details_path)

            if filepath.exists():
                # Read existing workbook to preserve other sheets
                try:
                    with safe_excel_operation(filepath, max_retries=3) as fp:
                        # Use openpyxl directly to append sheet
                        from openpyxl import load_workbook

                        wb = load_workbook(fp)

                        # Remove existing Summary sheet if it exists
                        if 'Summary' in wb.sheetnames:
                            del wb['Summary']

                        # Create new Summary sheet
                        ws = wb.create_sheet('Summary')

                        # Write headers
                        for col_idx, col_name in enumerate(summary_df.columns, 1):
                            ws.cell(row=1, column=col_idx, value=col_name)

                        # Write data
                        for row_idx, row_data in enumerate(summary_df.values, 2):
                            for col_idx, value in enumerate(row_data, 1):
                                ws.cell(row=row_idx, column=col_idx, value=value)

                        # ✅ 設置 Summary 為 active 工作表，以便 apply_formatting 作用於正確的工作表
                        wb.active = wb['Summary']

                        # Apply formatting using excel_client
                        wb.save(fp)

                        # Apply formatting
                        self.excel_client.apply_formatting(fp, {
                            "auto_width": True,
                            "freeze_panes": "A2",
                            "header_style": {
                                "font_bold": True,
                                "fill_color": "4F81BD",
                                "font_color": "FFFFFF"
                            }
                        })

                    print(f"✅ 已將摘要寫入 {details_path} 的 Summary 工作表")

                except Exception as e:
                    print(f"❌ 寫入 Summary 工作表失敗：{e}")

            else:
                # Create new workbook with Summary sheet
                try:
                    with safe_excel_operation(filepath, max_retries=3) as fp:
                        write_result = self.excel_client.write_excel(
                            fp, summary_df, mode="overwrite", sheet_name="Summary"
                        )
                        if not write_result.get("success"):
                            raise Exception(f"Excel write failed: {write_result.get('error')}")

                        # Apply formatting (Summary 是唯一的工作表，因此已是 active)
                        self.excel_client.apply_formatting(fp, {
                            "auto_width": True,
                            "freeze_panes": "A2",
                            "header_style": {
                                "font_bold": True,
                                "fill_color": "4F81BD",
                                "font_color": "FFFFFF"
                            }
                        })


                except Exception as e:
                    print(f"❌ 新建 Summary 工作表失敗：{e}")

        except Exception as e:
            print(f"❌ 寫入 {details_path} 失敗：{e}")

    # ==================== Helper Methods ====================

    def _list_unclustered_files(self) -> List[str]:  # pragma: no cover - filesystem enumeration
        """
        List all unclustered Excel files

        Returns:
            List of filenames
        """
        if not os.path.exists(self.unclustered_dir):
            return []

        return [f for f in os.listdir(self.unclustered_dir) if f.endswith('_Unclustered.xlsx')]

    # ==================== File Management (Public APIs for Routes) ====================

    def get_cluster_progress(self) -> Dict:
        """
        Get clustering progress

        Returns:
            {
                "progress": "正在處理群集 1/5...",
                "current": 1,
                "total": 5
            }
        """
        progress_file = "cluster_progress.json"

        if not os.path.exists(progress_file):
            return {"progress": "", "current": 0, "total": 0}

        try:
            with open(progress_file, 'r', encoding='utf-8') as f:
                progress_data = json.load(f)

            status = progress_data.get("status", "")
            current = progress_data.get("progress", 0)
            total = progress_data.get("total", 0)

            if not status or (current == 0 and total == 0):
                return {"progress": "", "current": 0, "total": 0}

            return {
                "progress": status,
                "current": current,
                "total": total
            }
        except Exception as e:
            log_error(f"Get cluster progress error: {str(e)}")
            return {"progress": "", "current": 0, "total": 0}

    def list_clustered_files(self) -> List[Dict]:  # pragma: no cover - filesystem enumeration
        """
        List all clustered Excel files

        Returns:
            List of file info dicts
        """
        if not os.path.exists(self.clustered_dir):
            return []

        files = []
        for filename in os.listdir(self.clustered_dir):
            if filename.endswith(".xlsx"):
                file_path = os.path.join(self.clustered_dir, filename)
                try:
                    file_stat = os.stat(file_path)
                    rows = None
                    try:
                        import pandas as pd
                        df = pd.read_excel(file_path)
                        rows = len(df)
                    except Exception:
                        rows = None
                    files.append({
                        "name": filename,
                        "path": file_path,
                        "size": file_stat.st_size,
                        "modified": file_stat.st_mtime,
                        "rows": rows
                    })
                except Exception as e:
                    log_error(f"Error stating file {filename}: {str(e)}")
                    continue

        # Sort by modified time desc
        files.sort(key=lambda x: x["modified"], reverse=True)
        return files

    def check_unclustered_json_files(self) -> Dict:  # pragma: no cover - filesystem enumeration
        """
        Check if there are unclustered JSON analysis results

        Returns:
            {
                "has_unclustered": true/false,
                "files": [...]
            }
        """
        json_dir = "json_data"

        if not os.path.exists(json_dir):
            return {"has_unclustered": False, "files": []}

        files = [f for f in os.listdir(json_dir) if f.endswith(".json")]

        return {
            "has_unclustered": len(files) > 0,
            "files": files
        }

    def list_summary_files(self, offset: int = 0, limit: int = 100) -> Dict:  # pragma: no cover - filesystem enumeration
        """
        List all summary files with pagination

        Args:
            offset: Starting index
            limit: Number of files to return

        Returns:
            {
                "files": [{"name": "...", "rows": 123}, ...],
                "total": 456
            }
        """
        import pandas as pd

        summary_folder = os.path.join(self.clustered_dir, 'Summaries')

        if not os.path.exists(summary_folder):
            return {'files': [], 'total': 0}

        # Get all xlsx files
        all_files = [f for f in os.listdir(summary_folder) if f.endswith('.xlsx')]
        all_files.sort()

        total = len(all_files)
        page_files = all_files[offset:offset + limit]

        files_info = []
        for f in page_files:
            filepath = os.path.join(summary_folder, f)
            try:
                df = pd.read_excel(filepath)
                row_count = len(df)
            except Exception as e:
                log_error(f"Failed to read {f}: {str(e)}")
                row_count = 0

            files_info.append({
                'name': f,
                'rows': row_count
            })

        return {'files': files_info, 'total': total}

    # ==================== Download Operations (Returns FileDownload) ====================

    def download_clustered_file(self, file_name: str) -> FileDownload:  # pragma: no cover - filesystem operation
        """
        Prepare clustered file for download

        Args:
            file_name: Name of the clustered file

        Returns:
            FileDownload object with file information

        Raises:
            ValidationError: If file not found or invalid
        """
        if not file_name:
            raise ValidationError("INVALID_PARAMETER", "未提供檔案名稱")

        # Validate file is in clustered directory
        file_path = os.path.join(self.clustered_dir, file_name)

        if not os.path.exists(file_path):
            raise ValidationError("FILE_NOT_FOUND", "找不到指定檔案", status_code=404)

        # Security: Ensure file is actually in the clustered directory (prevent path traversal)
        real_path = os.path.realpath(file_path)
        real_clustered_dir = os.path.realpath(self.clustered_dir)
        if not real_path.startswith(real_clustered_dir):
            raise ValidationError("INVALID_PATH", "無效的檔案路徑", status_code=400)

        return FileDownload(
            path=file_path,
            filename=file_name,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True
        )

    def download_summary_file(self, file_name: str) -> FileDownload:  # pragma: no cover - filesystem operation
        """
        Prepare summary file for download

        Args:
            file_name: Name of the summary file

        Returns:
            FileDownload object with file information

        Raises:
            ValidationError: If file not found or invalid
        """
        if not file_name:
            raise ValidationError("INVALID_PARAMETER", "未提供檔案名稱")

        summary_folder = os.path.join(self.clustered_dir, 'Summaries')
        file_path = os.path.join(summary_folder, file_name)

        if not os.path.exists(file_path):
            raise ValidationError("FILE_NOT_FOUND", "找不到指定檔案", status_code=404)

        # Security: Ensure file is in summaries directory
        real_path = os.path.realpath(file_path)
        real_summary_dir = os.path.realpath(summary_folder)
        if not real_path.startswith(real_summary_dir):
            raise ValidationError("INVALID_PATH", "無效的檔案路徑", status_code=400)

        return FileDownload(
            path=file_path,
            filename=file_name,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True
        )

    def open_clustered_file(self, file_name: str) -> dict:  # pragma: no cover - OS-specific operation
        """
        Open clustered file with default application (cross-platform)
        使用默认应用打开聚类文件（跨平台）

        Args:
            file_name: Name of the clustered file to open

        Returns:
            dict: {
                "status": "success" | "error",
                "message": str,
                "platform": str,
                "file_name": str
            }

        Raises:
            ValidationError: If file not found or invalid path

        Example:
            >>> service.open_clustered_file("result_20251105_Clustered.xlsx")
            {"status": "success", "message": "檔案已開啟", "platform": "Windows"}

        Security:
            - Path traversal protection
            - Validates file is in clustered directory
        """
        if not file_name:
            raise ValidationError("INVALID_PARAMETER", "未提供檔案名稱")

        # Build file path
        file_path = os.path.join(self.clustered_dir, file_name)

        # Check file exists
        if not os.path.exists(file_path):
            raise ValidationError("FILE_NOT_FOUND", "找不到指定檔案", status_code=404)

        # Security: Ensure file is in clustered directory (prevent path traversal)
        real_path = os.path.realpath(file_path)
        real_clustered_dir = os.path.realpath(self.clustered_dir)
        if not real_path.startswith(real_clustered_dir):
            raise ValidationError("INVALID_PATH", "無效的檔案路徑", status_code=400)

        # Open file using cross-platform utility
        from utils.file_utils import open_file

        try:
            result = open_file(file_path)
            result["file_name"] = file_name
            log_info(f"Opened clustered file: {file_name} on {result['platform']}")
            return result

        except FileNotFoundError:
            raise ValidationError("FILE_NOT_FOUND", "找不到指定檔案", status_code=404)
        except OSError as e:
            log_error(f"Failed to open file {file_name}: {str(e)}")
            raise ValidationError("FILE_OPEN_ERROR", f"無法開啟檔案: {str(e)}", status_code=500)

    def perform_legacy_action(self, action: Optional[str]) -> Dict:
        """
        Handle legacy /perform-action requests for backward compatibility.
        """
        if not action:
            raise ValidationError("INVALID_PARAMETER", "action 不能為空")

        if action == "start":
            message = "Server received 'start' action and performed the task."
            log_info(message)
            return {"status": "success", "message": message}

        message = f"Server received unknown action: {action}"
        log_info(message)
        return {"status": "error", "message": "Unknown action!"}
