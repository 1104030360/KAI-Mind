"""
Upload Routes Blueprint
工單上傳路由

Handles:
- File upload and validation
- Excel preview
- Ticket analysis
- Progress tracking

Following Linus philosophy:
- Simple: Just handle routing, business logic in services (Week 2)
- No breaking changes: Keep same API interface
"""

from flask import Blueprint, request, jsonify
import json
import os
import hashlib

from core import ValidationError, make_error_response, log_info, log_error, get_service


# ==================== Blueprint Definition ====================

upload_bp = Blueprint('upload', __name__)


# ==================== Routes ====================

@upload_bp.route('/preview', methods=['POST'])
def preview_excel():
    """Preview Excel file (first 50 rows)"""
    try:

        file = request.files.get('file')
        ticket_service = get_service("ticket")
        result = ticket_service.preview_file(file)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Preview error: {str(e)}", exc_info=True)
        return make_error_response("EXCEL_PROCESSING_ERROR", f"Excel 預覽失敗: {str(e)}", status_code=500)


@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    """Upload and analyze Excel file"""
    try:
        log_info("📥 Upload request received")

        # Validate file presence
        if 'file' not in request.files:
            raise ValidationError("FILE_MISSING", "沒有找到檔案欄位")

        file = request.files['file']

        # Parse parameters
        weights = None
        weights_raw = request.form.get('weights')
        if weights_raw:
            try:
                weights = json.loads(weights_raw)
            except Exception as e:
                raise ValidationError("INVALID_PARAMETER", f"權重解析失敗: {str(e)}")

        try:
            resolution_priority = json.loads(request.form.get('resolution_priority', '[]'))
            summary_priority = json.loads(request.form.get('summary_priority', '[]'))
        except Exception as e:
            raise ValidationError("INVALID_PARAMETER", f"欄位順位解析失敗: {str(e)}")

        # Use TicketService for complete workflow

        ticket_service = get_service("ticket")
        result = ticket_service.upload_and_analyze(
            file,
            weights=weights,
            resolution_priority=resolution_priority,
            summary_priority=summary_priority
        )

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Upload error: {str(e)}", exc_info=True)
        return make_error_response("INTERNAL_SERVER_ERROR", "上傳處理失敗", status_code=500)


@upload_bp.route('/progress', methods=['GET'])
def get_progress():
    """
    Get upload/analysis progress

    Response:
        {
            "progress": "✅ 開始分析 ...\n正在處理第 10 筆...",
            "percentage": 45
        }
    """
    try:
        # Use TicketService for progress tracking (不再依賴全域變數)

        ticket_service = get_service("ticket")
        progress_data = ticket_service.get_upload_progress()

        return jsonify({
            "progress": progress_data.get("progress", ""),
            "percentage": progress_data.get("percentage", 0)
        }), 200

    except Exception as e:
        log_error(f"Get progress error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得進度失敗", status_code=500)


# ==================== File Management ====================

@upload_bp.route('/files', methods=['GET'])
@upload_bp.route('/uploaded-files', methods=['GET'])
def get_file_list():
    """List all uploaded files"""
    try:

        ticket_service = get_service("ticket")
        files = ticket_service.list_uploaded_files()

        return jsonify({'files': files}), 200

    except Exception as e:
        log_error(f"List files error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得檔案列表失敗", status_code=500)


@upload_bp.route('/compare-file', methods=['POST'])
def compare_file():
    """Compare uploaded file content against existing uploads"""
    try:
        file = request.files.get('file')
        if not file or file.filename == '':
            raise ValidationError("FILE_MISSING", "未提供檔案")

        file_hash = hashlib.md5(file.read()).hexdigest()

        duplicate_match = None
        upload_folder = 'uploads'
        if os.path.exists(upload_folder):
            for existing in os.listdir(upload_folder):
                existing_path = os.path.join(upload_folder, existing)
                if not os.path.isfile(existing_path):
                    continue
                with open(existing_path, 'rb') as f:
                    existing_hash = hashlib.md5(f.read()).hexdigest()
                    if existing_hash == file_hash:
                        duplicate_match = existing
                        break

        return jsonify({
            "duplicate": duplicate_match is not None,
            "matched_file": duplicate_match
        }), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Compare file error: {str(e)}")
        return make_error_response(
            "INTERNAL_SERVER_ERROR",
            "檢查檔案是否重複失敗",
            status_code=500
        )


# ==================== Health Check ====================

@upload_bp.route('/ping', methods=['GET'])
def ping():
    """Simple health check endpoint"""
    return "pong", 200
