"""
History Service
历史记录服务

Handles:
- Historical analysis results management
- Result file CRUD operations
- JSON and Excel file management

Following Linus philosophy:
- Simple: File-based operations
- Safe: Validate paths before deletion
- No breaking changes: Keep same behavior
"""

import os
import json
import shutil
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from core import ValidationError, log_info, log_error, FileDownload
from core.config_loader import BASE_DIR


class HistoryService:
    """
    History management service

    Responsibilities:
    - List historical analysis results
    - Retrieve specific results
    - Delete results (JSON + Excel)
    - Clear all history
    - Provide file paths for download
    """

    def __init__(self):
        """Initialize HistoryService with absolute paths based on BASE_DIR"""
        self.base_dir = BASE_DIR
        self.json_dir = str(BASE_DIR / "json_data")
        self.unclustered_dir = str(BASE_DIR / "excel_result_Unclustered")
        self.clustered_dir = str(BASE_DIR / "excel_result_Clustered")
        self.uploads_dir = str(BASE_DIR / "uploads")

    # ==================== List Operations ====================

    def list_history(self) -> List[Dict]:
        """
        List all historical analysis results

        Returns:
            List of result metadata dicts
        """
        if not os.path.exists(self.json_dir):
            return []

        def parse_analysis_time(value: str) -> Optional[datetime]:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                try:
                    return datetime.strptime(value, fmt)
                except (TypeError, ValueError):
                    continue
            return None

        def parse_uid_timestamp(uid: str) -> Optional[datetime]:
            try:
                return datetime.strptime(uid.replace("result_", ""), "%Y%m%d_%H%M%S")
            except ValueError:
                return None

        sortable_entries: List[Tuple[datetime, Dict]] = []
        for filename in os.listdir(self.json_dir):
            if filename.endswith(".json"):
                file_path = os.path.join(self.json_dir, filename)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)

                    uid = filename.replace(".json", "")
                    records = data.get("data") if isinstance(data.get("data"), list) else []
                    record_count = len(records)

                    analysis_time = data.get("analysisTime") or data.get("analysis_time") or ""
                    analysis_dt = parse_analysis_time(analysis_time)
                    uid_dt = parse_uid_timestamp(uid)
                    if not analysis_dt:
                        analysis_dt = uid_dt
                        if analysis_dt:
                            analysis_time = analysis_dt.strftime("%Y-%m-%d %H:%M:%S")

                    if not analysis_time and record_count == 0:
                        # Skip empty/placeholder results
                        continue

                    entry = {
                        "uid": uid,
                        "file_name": data.get("file", "unknown"),
                        "created_at": analysis_time,
                        "record_count": record_count,
                        "summary": data.get("summary", {})
                    }
                    sort_dt = analysis_dt or uid_dt or datetime.min
                    uid_dt = uid_dt or sort_dt
                    sortable_entries.append((sort_dt, uid_dt, entry))
                except Exception as e:
                    log_error(f"Error reading {filename}: {str(e)}")
                    continue

        # Sort by created_at desc
        results = [
            entry for *_, entry in sorted(
                sortable_entries,
                key=lambda item: (item[0], item[1]),
                reverse=True
            )
        ]

        log_info(f"Listed {len(results)} history records")
        return results

    def get_result(self, uid: str) -> Dict:
        """
        Get specific analysis result

        Args:
            uid: Result UID (e.g., "result_20251104_123456")

        Returns:
            Result data dict

        Raises:
            ValidationError: If result not found
        """
        json_path = os.path.join(self.json_dir, f"{uid}.json")

        if not os.path.exists(json_path):
            raise ValidationError("RESULT_NOT_FOUND", f"找不到結果: {uid}", status_code=404)

        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            log_info(f"Retrieved result: {uid}")
            return data
        except Exception as e:
            log_error(f"Get result error: {str(e)}")
            raise ValidationError("RESULT_READ_ERROR", f"讀取結果失敗: {str(e)}")

    # ==================== Delete Operations ====================

    def delete_result(self, uid: str) -> Dict:
        """
        Delete analysis result (JSON + Excel files)

        Args:
            uid: Result UID to delete

        Returns:
            {
                "status": "success",
                "message": "...",
                "deleted_files": ["file1", "file2"]
            }

        Raises:
            ValidationError: If result not found
        """
        json_path = os.path.join(self.json_dir, f"{uid}.json")

        if not os.path.exists(json_path):
            raise ValidationError("RESULT_NOT_FOUND", f"找不到結果: {uid}", status_code=404)

        deleted_files = []

        try:
            # Delete JSON file
            os.remove(json_path)
            deleted_files.append(f"{uid}.json")
            log_info(f"Deleted JSON: {json_path}")

            # Delete unclustered Excel file
            excel_name = f"{uid}_Unclustered.xlsx"
            excel_path = os.path.join(self.unclustered_dir, excel_name)
            if os.path.exists(excel_path):
                os.remove(excel_path)
                deleted_files.append(excel_name)
                log_info(f"Deleted Excel: {excel_path}")

            # Delete clustered Excel file (if exists)
            clustered_name = f"{uid}_Clustered.xlsx"
            clustered_path = os.path.join(self.clustered_dir, clustered_name)
            if os.path.exists(clustered_path):
                os.remove(clustered_path)
                deleted_files.append(clustered_name)
                log_info(f"Deleted clustered Excel: {clustered_path}")

            # Delete original upload file
            timestamp = uid.replace("result_", "")
            original_name = f"original_{timestamp}.xlsx"
            original_path = os.path.join(self.uploads_dir, original_name)
            if os.path.exists(original_path):
                os.remove(original_path)
                deleted_files.append(original_name)
                log_info(f"Deleted original: {original_path}")

            return {
                "status": "success",
                "message": f"已刪除結果及相關檔案",
                "deleted_files": deleted_files
            }

        except Exception as e:
            log_error(f"Delete result error: {str(e)}")
            raise ValidationError("DELETE_ERROR", f"刪除結果失敗: {str(e)}")

    def clear_all_history(self) -> Dict:
        """
        Clear all historical analysis results

        Returns:
            {
                "status": "success",
                "message": "...",
                "deleted_count": 123
            }
        """
        try:
            deleted_count = 0

            # Clear JSON files
            if os.path.exists(self.json_dir):
                files = [f for f in os.listdir(self.json_dir) if f.endswith('.json')]
                for f in files:
                    os.remove(os.path.join(self.json_dir, f))
                deleted_count += len(files)

            # Clear unclustered Excel files
            if os.path.exists(self.unclustered_dir):
                files = [f for f in os.listdir(self.unclustered_dir) if f.endswith('.xlsx')]
                for f in files:
                    os.remove(os.path.join(self.unclustered_dir, f))
                deleted_count += len(files)

            # Clear uploads
            if os.path.exists(self.uploads_dir):
                files = [f for f in os.listdir(self.uploads_dir) if f.endswith('.xlsx')]
                for f in files:
                    os.remove(os.path.join(self.uploads_dir, f))
                deleted_count += len(files)

            log_info(f"Cleared all history: {deleted_count} files deleted")

            return {
                "status": "success",
                "message": f"已清空所有歷史記錄，共刪除 {deleted_count} 個檔案",
                "deleted_count": deleted_count
            }

        except Exception as e:
            log_error(f"Clear history error: {str(e)}")
            raise ValidationError("CLEAR_ERROR", f"清空歷史記錄失敗: {str(e)}")

    # ==================== File Path Retrieval (for downloads) ====================

    def get_result_file_path(self, uid: str) -> str:
        """
        Get Excel result file path for download

        Args:
            uid: Result UID

        Returns:
            File path

        Raises:
            ValidationError: If file not found
        """
        excel_name = f"{uid}_Unclustered.xlsx"
        excel_path = os.path.join(self.unclustered_dir, excel_name)

        if not os.path.exists(excel_path):
            raise ValidationError("FILE_NOT_FOUND", f"找不到結果檔案: {excel_name}", status_code=404)

        return excel_path

    def get_json_file_path(self, uid: str) -> str:
        """
        Get JSON file path for download

        Args:
            uid: Result UID

        Returns:
            File path

        Raises:
            ValidationError: If file not found
        """
        json_path = os.path.join(self.json_dir, f"{uid}.json")

        if not os.path.exists(json_path):
            raise ValidationError("FILE_NOT_FOUND", f"找不到 JSON 檔案: {uid}.json", status_code=404)

        return json_path

    def get_original_file_path(self, uid: str) -> str:
        """
        Get original uploaded file path for download

        Args:
            uid: Result UID

        Returns:
            File path

        Raises:
            ValidationError: If file not found
        """
        timestamp = uid.replace("result_", "")
        original_name = f"original_{timestamp}.xlsx"
        original_path = os.path.join(self.uploads_dir, original_name)

        if not os.path.exists(original_path):
            raise ValidationError("FILE_NOT_FOUND", f"找不到原始檔案: {original_name}", status_code=404)

        return original_path

    # ==================== Download Operations (Returns FileDownload) ====================

    def download_result(self, uid: str) -> FileDownload:
        """
        Prepare Excel result file for download

        Args:
            uid: Result UID

        Returns:
            FileDownload object with file information

        Raises:
            ValidationError: If file not found
        """
        file_path = self.get_result_file_path(uid)

        return FileDownload(
            path=file_path,
            filename=f"{uid}_Unclustered.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True
        )

    def download_json(self, uid: str) -> FileDownload:
        """
        Prepare JSON file for download

        Args:
            uid: Result UID

        Returns:
            FileDownload object with file information

        Raises:
            ValidationError: If file not found
        """
        file_path = self.get_json_file_path(uid)

        return FileDownload(
            path=file_path,
            filename=f"{uid}.json",
            mimetype="application/json",
            as_attachment=True
        )

    def download_excel(self, uid: str) -> FileDownload:
        """
        Prepare Excel result file for download (alias for download_result)

        Args:
            uid: Result UID

        Returns:
            FileDownload object with file information

        Raises:
            ValidationError: If file not found
        """
        return self.download_result(uid)

    def download_original(self, uid: str) -> FileDownload:
        """
        Prepare original uploaded file for download

        Args:
            uid: Result UID

        Returns:
            FileDownload object with file information

        Raises:
            ValidationError: If file not found
        """
        file_path = self.get_original_file_path(uid)
        timestamp = uid.replace("result_", "")

        return FileDownload(
            path=file_path,
            filename=f"original_{timestamp}.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True
        )

    # ==================== Aggregated Queries ====================

    def get_all_results(
        self,
        page: int = 1,
        per_page: int = 100
    ) -> Dict:
        """
        Get all results with pagination

        Args:
            page: Page number (1-indexed)
            per_page: Results per page

        Returns:
            {
                "results": [...],
                "page": 1,
                "per_page": 100,
                "total": 456
            }
        """
        all_results = self.list_history()
        total = len(all_results)

        # Pagination
        start = (page - 1) * per_page
        end = start + per_page
        paginated = all_results[start:end]

        return {
            "results": paginated,
            "page": page,
            "per_page": per_page,
            "total": total
        }

    def get_results_with_details(
        self,
        start: int = 0,
        limit: int = 20,
        days: Optional[str] = None
    ) -> Dict:
        """
        Get analysis results with full details for result page display

        Args:
            start: Starting offset (0-indexed)
            limit: Number of results to return
            days: Filter by days ("all", "0" for today, "1", "3", "7", "30")

        Returns:
            {
                "data": [...],  # Full result details
                "weights": {...},  # Weight configuration
                "total": 456
            }
        """
        if not os.path.exists(self.json_dir):
            return {"data": [], "weights": {}, "total": 0}

        # Calculate date filter
        filter_start_date = None
        if days is not None and days != "all":
            now = datetime.now()
            if days == "0":
                # Today only (from 00:00)
                filter_start_date = datetime(now.year, now.month, now.day)
            else:
                try:
                    days_int = int(days)
                    filter_start_date = now - timedelta(days=days_int)
                except ValueError:
                    pass

        # Collect all result data
        def parse_analysis_time(value: str) -> Optional[datetime]:
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                try:
                    return datetime.strptime(value, fmt)
                except (TypeError, ValueError):
                    continue
            return None

        def parse_uid_timestamp(uid: str) -> Optional[datetime]:
            try:
                return datetime.strptime(uid.replace("result_", ""), "%Y%m%d_%H%M%S")
            except ValueError:
                return None

        all_records: List[Tuple[datetime, Dict]] = []
        global_weights = {}

        for filename in os.listdir(self.json_dir):
            if not filename.endswith(".json"):
                continue

            file_path = os.path.join(self.json_dir, filename)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                uid = filename.replace(".json", "")
                records = data.get("data") if isinstance(data.get("data"), list) else []

                # Get weights from first file that has it
                if not global_weights and data.get("weights"):
                    global_weights = data.get("weights", {})

                # Process each record in the file
                for record in records:
                    analysis_time = record.get("analysisTime") or record.get("analysis_time") or ""
                    record_dt = parse_analysis_time(analysis_time)

                    if not record_dt:
                        uid_dt = parse_uid_timestamp(uid)
                        if uid_dt:
                            record_dt = uid_dt
                            analysis_time = uid_dt.strftime("%Y-%m-%d %H:%M:%S")

                    # Apply date filter
                    if filter_start_date and record_dt and record_dt < filter_start_date:
                        continue

                    # Build result entry with all fields needed by frontend
                    entry = {
                        "id": record.get("id") or record.get("uid") or uid,
                        "analysisTime": analysis_time,
                        "severityScore": record.get("severityScore", 0),
                        "frequencyScore": record.get("frequencyScore", 0),
                        "impactScore": record.get("impactScore", 0),
                        "component": record.get("component") or record.get("configurationItem") or "",
                        "problem": record.get("problem") or record.get("Problem") or "",
                        "solution": record.get("solution") or record.get("Solution") or "",
                        "riskLevel": record.get("riskLevel") or record.get("risk_level") or "低風險",
                        "location": record.get("location") or record.get("Location") or "",
                        "weights": record.get("weights") or global_weights,
                    }

                    sort_dt = record_dt or datetime.min
                    all_records.append((sort_dt, entry))

            except Exception as e:
                log_error(f"Error reading {filename}: {str(e)}")
                continue

        # Sort by analysis time descending
        all_records.sort(key=lambda x: x[0], reverse=True)

        # Apply pagination
        total = len(all_records)
        paginated = [entry for _, entry in all_records[start:start + limit]]

        log_info(f"Retrieved {len(paginated)} results (start={start}, limit={limit}, days={days}, total={total})")

        return {
            "data": paginated,
            "weights": global_weights,
            "total": total
        }
