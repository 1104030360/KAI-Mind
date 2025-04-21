"""
Cluster Routes Blueprint
工單聚類路由

Handles:
- Clustering analysis
- Cluster results viewing
- Clustered file management

Following Linus philosophy:
- Simple: Basic routing, business logic in Week 2
- No breaking changes: Keep same API
"""

from flask import Blueprint, request, jsonify, render_template, send_file
from core import ValidationError, make_error_response, log_info, log_error, get_service
from api import get_json_or_400


# ==================== Blueprint Definition ====================

cluster_bp = Blueprint('cluster', __name__)


# ==================== Routes ====================

@cluster_bp.route('/generate_cluster', methods=['GET'])
def generate_cluster():
    """Render cluster generation UI page"""
    return render_template('generate_cluster.html')


@cluster_bp.route('/cluster-excel', methods=['POST'])
def cluster_excel():
    """
    Perform clustering analysis on uploaded tickets

    Request:
        {
            "json_file_name": "result_20251104_123456.json",
            "method": "rule-based" | "kmeans" | "hdbscan"
        }

    Response:
        {
            "status": "success",
            "file_path": "excel_result_Clustered/...",
            "cluster_count": 5
        }

    Note: Business logic will be moved to ClusterService in Week 2
    """
    # Phase 12: JSON validation before try block (silent=True for optional body)
    data = get_json_or_400(silent=True)

    try:
        json_file_name = data.get('json_file_name')
        method = data.get('method', 'rule-based')

        log_info(f"Clustering request: {json_file_name}, method: {method}")

        # Use ClusterService for clustering (不再回調Analysis.py)

        cluster_service = get_service("cluster")
        result = cluster_service.perform_clustering()

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Clustering error: {str(e)}", exc_info=True)
        return make_error_response("CLUSTERING_ERROR", f"聚類分析失敗: {str(e)}", status_code=500)


@cluster_bp.route('/cluster-progress', methods=['GET'])
def cluster_progress():
    """Get clustering progress"""
    try:

        cluster_service = get_service("cluster")
        progress = cluster_service.get_cluster_progress()

        return jsonify(progress), 200

    except Exception as e:
        log_error(f"Get cluster progress error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得聚類進度失敗", status_code=500)


@cluster_bp.route('/clustered-files', methods=['GET'])
def clustered_files():
    """List all clustered Excel files"""
    try:

        cluster_service = get_service("cluster")
        files = cluster_service.list_clustered_files()

        return jsonify({"files": files}), 200

    except Exception as e:
        log_error(f"List clustered files error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得聚類檔案列表失敗", status_code=500)


@cluster_bp.route('/download-clustered', methods=['GET'])
def download_clustered():
    """
    Download clustered Excel file

    Query params:
        - file_name: Name of the file to download

    Returns:
        Excel file as attachment
    """
    try:
        file_name = request.args.get('file_name') or request.args.get('file')

        if not file_name:
            raise ValidationError("INVALID_PARAMETER", "未提供檔案名稱")


        cluster_service = get_service("cluster")
        file_info = cluster_service.download_clustered_file(file_name)

        log_info(f"Downloading clustered file: {file_name}")

        return send_file(
            file_info.path,
            as_attachment=file_info.as_attachment,
            download_name=file_info.filename,
            mimetype=file_info.mimetype
        )

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Download clustered file error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "下載檔案失敗", status_code=500)


@cluster_bp.route('/open-clustered', methods=['GET'])
def open_clustered():
    """
    Open clustered Excel file with default application (cross-platform)

    Query params:
        - file_name: Name of the file to open

    Returns:
        {
            "status": "success",
            "message": "檔案已開啟",
            "platform": "Windows" | "macOS" | "Linux",
            "file_name": "..."
        }

    Supports:
        - Windows (os.startfile)
        - macOS (open command)
        - Linux (xdg-open command)
    """
    try:
        file_name = request.args.get('file_name')

        if not file_name:
            raise ValidationError("INVALID_PARAMETER", "未提供檔案名稱")


        cluster_service = get_service("cluster")
        result = cluster_service.open_clustered_file(file_name)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Open clustered file error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "開啟檔案失敗", status_code=500)


@cluster_bp.route('/check-unclustered', methods=['GET'])
def check_unclustered():
    """Check if there are unclustered analysis results"""
    try:

        cluster_service = get_service("cluster")
        result = cluster_service.check_unclustered_json_files()

        # 兼容舊前端欄位名稱 exists
        if "exists" not in result:
            result["exists"] = result.get("has_unclustered", False)

        return jsonify(result), 200

    except Exception as e:
        log_error(f"Check unclustered error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "檢查未聚類檔案失敗", status_code=500)


@cluster_bp.route('/download-summary', methods=['GET'])
def download_summary():
    """
    Download a summary file

    Query params:
        file: Filename to download

    Returns:
        File download or error
    """
    try:
        filename = request.args.get('file')
        if not filename:
            raise ValidationError("INVALID_PARAMETER", "缺少 file 參數", status_code=400)


        cluster_service = get_service("cluster")
        file_info = cluster_service.download_summary_file(filename)

        return send_file(
            file_info.path,
            as_attachment=file_info.as_attachment,
            download_name=file_info.filename,
            mimetype=file_info.mimetype
        )

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Download summary error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "下載檔案失敗", status_code=500)


@cluster_bp.route('/summary-files', methods=['GET'])
def list_summary_files():
    """List all summary files with pagination"""
    try:

        offset = int(request.args.get('offset', 0))
        limit = int(request.args.get('limit', 100))

        cluster_service = get_service("cluster")
        result = cluster_service.list_summary_files(offset=offset, limit=limit)

        return jsonify(result), 200

    except Exception as e:
        log_error(f"List summary files error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得檔案列表失敗", status_code=500)


# ==================== Knowledge Base Routes ====================

@cluster_bp.route('/kb-status', methods=['GET'])
def kb_status():
    """Check knowledge base building status"""
    try:
        kb_service = get_service("kb")
        status = kb_service.get_kb_status()
        if "building" not in status:
            status["building"] = bool(status.get("is_building"))
        return jsonify(status), 200
    except Exception as e:
        log_error(f"KB status error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得 KB 狀態失敗", status_code=500)


@cluster_bp.route('/perform-action', methods=['POST'])
def perform_action():
    """
    Perform action (kept for backward compatibility with run_analysis.py)

    Note: This is a legacy endpoint for compatibility
    """
    # Phase 12: JSON validation (silent=True for legacy compatibility)
    data = get_json_or_400(silent=True)

    try:
        action = data.get('action')

        cluster_service = get_service("cluster")
        result = cluster_service.perform_legacy_action(action)
        status_code = 200 if result.get("status") == "success" else 400
        return jsonify(result), status_code
    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Perform action error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "執行動作失敗", status_code=500)
