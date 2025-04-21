"""
History Routes Blueprint
歷史記錄路由

Handles:
- Historical analysis results viewing
- Result file management
- Result deletion

Following Linus philosophy:
- Simple: Just routing, business logic in HistoryService
- No breaking changes: Keep same API
"""

from flask import Blueprint, request, jsonify, render_template, send_file
from core import ValidationError, make_error_response, log_info, log_error, get_service


# ==================== Blueprint Definition ====================

history_bp = Blueprint('history', __name__)


# ==================== Routes ====================

@history_bp.route('/history', methods=['GET'])
def history_page():
    """Render history UI page"""
    return render_template('history.html')


@history_bp.route('/history-list', methods=['GET'])
def history_list():
    """List all historical analysis results with pagination"""
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('pageSize', 9, type=int)

        history_service = get_service("history")
        all_results = history_service.list_history()
        total = len(all_results)

        # Calculate pagination
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_results = all_results[start_idx:end_idx]

        return jsonify({
            "results": paginated_results,
            "records": paginated_results,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": (total + page_size - 1) // page_size  # Ceiling division
        }), 200

    except Exception as e:
        log_error(f"List history error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得歷史記錄列表失敗", status_code=500)


@history_bp.route('/results/<uid>', methods=['GET'])
def get_result(uid):
    """Get specific analysis result"""
    try:

        history_service = get_service("history")
        result = history_service.get_result(uid)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get result error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得結果失敗", status_code=500)


@history_bp.route('/delete-result/<uid>', methods=['DELETE'])
def delete_result(uid):
    """Delete analysis result"""
    try:

        history_service = get_service("history")
        result = history_service.delete_result(uid)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Delete result error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "刪除結果失敗", status_code=500)


@history_bp.route('/clear-history', methods=['POST'])
def clear_history():
    """Clear all historical records"""
    try:

        history_service = get_service("history")
        result = history_service.clear_all_history()

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Clear history error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "清空歷史記錄失敗", status_code=500)


# ==================== Download Operations ====================

@history_bp.route('/download-result/<uid>', methods=['GET'])
def download_result(uid):
    """Download Excel result file"""
    try:

        history_service = get_service("history")
        file_info = history_service.download_result(uid)

        log_info(f"Downloading result: {uid}")

        return send_file(
            file_info.path,
            as_attachment=file_info.as_attachment,
            download_name=file_info.filename,
            mimetype=file_info.mimetype
        )

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Download result error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "下載檔案失敗", status_code=500)


@history_bp.route('/get-json', methods=['GET'])
def get_json():
    """Get JSON file"""
    try:
        uid = request.args.get('uid')

        if not uid:
            raise ValidationError("INVALID_PARAMETER", "缺少 UID 參數")


        history_service = get_service("history")
        file_info = history_service.download_json(uid)

        return send_file(
            file_info.path,
            as_attachment=file_info.as_attachment,
            download_name=file_info.filename,
            mimetype=file_info.mimetype
        )

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get JSON error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得 JSON 失敗", status_code=500)


@history_bp.route('/download-excel', methods=['GET'])
def download_excel():
    """Download Excel file"""
    try:
        uid = request.args.get('uid')

        if not uid:
            raise ValidationError("INVALID_PARAMETER", "缺少 UID 參數")


        history_service = get_service("history")
        file_info = history_service.download_excel(uid)

        return send_file(
            file_info.path,
            as_attachment=file_info.as_attachment,
            download_name=file_info.filename,
            mimetype=file_info.mimetype
        )

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Download Excel error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "下載 Excel 失敗", status_code=500)


@history_bp.route('/download-original', methods=['GET'])
def download_original():
    """Download original uploaded file"""
    try:
        uid = request.args.get('uid')

        if not uid:
            raise ValidationError("INVALID_PARAMETER", "缺少 UID 參數")


        history_service = get_service("history")
        file_info = history_service.download_original(uid)

        return send_file(
            file_info.path,
            as_attachment=file_info.as_attachment,
            download_name=file_info.filename,
            mimetype=file_info.mimetype
        )

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Download original error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "下載原始檔案失敗", status_code=500)


# ==================== Aggregated Queries ====================

@history_bp.route('/get-results', methods=['GET'])
def get_results():
    """
    Get all results with pagination and filtering

    Query params (new API - used by result.js):
        start: Starting offset (0-indexed)
        limit: Number of results to return
        days: Filter by days ("all", "0" for today, "1", "3", "7", "30")

    Query params (legacy API - for backward compatibility):
        page: Page number (1-indexed)
        per_page: Results per page
    """
    try:
        history_service = get_service("history")

        # Check if using new API (start/limit) or legacy API (page/per_page)
        start = request.args.get('start', type=int)
        limit = request.args.get('limit', type=int)
        days = request.args.get('days', type=str)

        if start is not None or limit is not None or days is not None:
            # New API: use get_results_with_details
            start = start if start is not None else 0
            limit = limit if limit is not None else 20
            result = history_service.get_results_with_details(
                start=start,
                limit=limit,
                days=days
            )
        else:
            # Legacy API: use get_all_results
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 100, type=int)
            result = history_service.get_all_results(page=page, per_page=per_page)

        return jsonify(result), 200

    except Exception as e:
        log_error(f"Get results error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得結果列表失敗", status_code=500)


# ==================== Phase 15: OneDrive Sync Operations ====================

@history_bp.route('/api/sync-status', methods=['GET'])
def get_sync_status():
    """
    Phase 15: Get OneDrive sync status summary.

    Returns:
        {
            "pending": int,      # Records not yet exported
            "synced": int,       # Records already exported
            "total": int,        # Total records
            "onedrive_path": str # Configured OneDrive path
        }
    """
    try:
        from build_kb import get_sync_status_summary, get_sync_target_path
        import os

        summary = get_sync_status_summary()
        onedrive_path = get_sync_target_path()

        return jsonify({
            "status": "success",
            "pending": summary.get("pending", 0),
            "synced": summary.get("synced", 0),
            "total": summary.get("total", 0),
            "onedrive_path": onedrive_path,
            "onedrive_exists": os.path.exists(os.path.dirname(onedrive_path)) if onedrive_path else False
        }), 200

    except Exception as e:
        log_error(f"Get sync status error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得同步狀態失敗", status_code=500)


@history_bp.route('/api/export-to-onedrive', methods=['POST'])
def export_to_onedrive():
    """
    Phase 15: Export all SQLite records to OneDrive Excel file.

    This will:
    1. Export all records from SQLite to IncidentAnalysisDB.xlsx
    2. Update sync_status to 'synced' for all exported records
    3. Place the file in the configured OneDrive path

    Returns:
        {
            "success": bool,
            "exported": int,     # Number of records exported
            "path": str,         # Path to exported file
            "message": str       # Status message
        }
    """
    try:
        from build_kb import export_to_onedrive_excel

        result = export_to_onedrive_excel()

        if result.get("success"):
            log_info(f"Exported {result.get('exported', 0)} records to OneDrive")
            return jsonify({
                "status": "success",
                **result
            }), 200
        else:
            return jsonify({
                "status": "error",
                **result
            }), 400

    except Exception as e:
        log_error(f"Export to OneDrive error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", f"匯出到 OneDrive 失敗: {str(e)}", status_code=500)


@history_bp.route('/api/rebuild-from-json', methods=['POST'])
def rebuild_from_json():
    """
    Phase 15: Rebuild SQLite database from json_data/ directory.

    This will:
    1. Sync all JSON files in json_data/ to SQLite
    2. Rebuild FAISS index from SQLite
    3. Set sync_status to 'pending' for all new/updated records

    Returns:
        {
            "success": bool,
            "inserted": int,
            "updated": int,
            "skipped": int,
            "total": int,
            "message": str
        }
    """
    try:
        from build_kb import sync_json_data_to_sqlite, sync_faiss_with_sqlite, SQLITE_DB

        # Sync json_data to SQLite
        result = sync_json_data_to_sqlite()

        # Rebuild FAISS index
        try:
            sync_faiss_with_sqlite(SQLITE_DB)
            faiss_status = "FAISS index rebuilt"
        except Exception as e:
            faiss_status = f"FAISS rebuild failed: {str(e)}"

        log_info(f"Rebuild from JSON: {result}, {faiss_status}")

        return jsonify({
            "status": "success",
            **result,
            "faiss_status": faiss_status,
            "message": f"✅ 重建完成：新增 {result['inserted']}、更新 {result['updated']}、略過 {result['skipped']} 筆"
        }), 200

    except Exception as e:
        log_error(f"Rebuild from JSON error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", f"重建資料庫失敗: {str(e)}", status_code=500)
