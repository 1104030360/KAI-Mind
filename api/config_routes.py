"""
Config Routes Blueprint
系統配置路由

Handles:
- Weight configuration
- Prompt configuration
- System settings

Following Linus philosophy:
- Simple: Just routing, business logic in ConfigService
- No breaking changes: Keep same API interface
"""

from flask import Blueprint, request, jsonify, render_template
from core import ValidationError, make_error_response, log_info, log_error, get_service
from api import get_json_or_400


# ==================== Blueprint Definition ====================

config_bp = Blueprint('config', __name__)


# ==================== Routes ====================

@config_bp.route('/config', methods=['GET'])
def config_page():
    """Render configuration UI page"""
    return render_template('config.html')


# ==================== Weight Configuration ====================

@config_bp.route('/config/weight', methods=['GET'])
def get_weight_config():
    """Get weight configuration"""
    try:

        config_service = get_service("config")
        config = config_service.get_weight_config()

        return jsonify(config), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get weight config error: {str(e)}")
        return make_error_response("CONFIG_NOT_FOUND", "取得權重配置失敗", status_code=500)


@config_bp.route('/config/weight', methods=['POST'])
def update_weight_config():
    """Update weight configuration"""
    # Phase 12: JSON validation before try block to allow proper 400 response
    data = get_json_or_400()

    try:
        severity_weight = data.get("severityWeight", data.get("severity_weight"))
        frequency_weight = data.get("frequencyWeight", data.get("frequency_weight"))

        if severity_weight is None or frequency_weight is None:
            raise ValidationError("INVALID_PARAMETER", "缺少必要的權重參數")


        config_service = get_service("config")
        config = config_service.update_weight_config(severity_weight, frequency_weight)

        return jsonify({
            "status": "success",
            "message": "權重配置已更新",
            "config": config
        }), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Update weight config error: {str(e)}", exc_info=True)
        return make_error_response("INTERNAL_SERVER_ERROR", "更新權重配置失敗", status_code=500)


# ==================== Risk Weights Configuration ====================

@config_bp.route('/config/risk-weights', methods=['GET'])
def get_risk_weights():
    """Get risk component weights configuration"""
    try:

        config_service = get_service("config")
        config = config_service.get_risk_weights()

        return jsonify(config), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get risk weights error: {str(e)}")
        return make_error_response("CONFIG_NOT_FOUND", "取得細項權重配置失敗", status_code=500)


@config_bp.route('/config/risk-weights', methods=['POST'])
def update_risk_weights():
    """Update risk component weights configuration"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:

        # Extract all 6 component weights
        keyword = data.get("keyword")
        multi_user = data.get("multi_user")
        escalation = data.get("escalation")
        component_freq = data.get("component_freq")
        entity_freq = data.get("entity_freq")
        time_cluster = data.get("time_cluster")

        # Validate all weights are provided
        if any(w is None for w in [keyword, multi_user, escalation, component_freq, entity_freq, time_cluster]):
            raise ValidationError("INVALID_PARAMETER", "缺少必要的細項權重參數")


        config_service = get_service("config")
        config = config_service.update_risk_weights(
            keyword=keyword,
            multi_user=multi_user,
            escalation=escalation,
            component_freq=component_freq,
            entity_freq=entity_freq,
            time_cluster=time_cluster
        )

        return jsonify({
            "status": "success",
            "message": "細項權重配置已更新",
            "config": config
        }), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Update risk weights error: {str(e)}", exc_info=True)
        return make_error_response("INTERNAL_SERVER_ERROR", "更新細項權重配置失敗", status_code=500)


# ==================== Prompt Configuration ====================

@config_bp.route('/config/prompt', methods=['GET'])
def get_prompt_config():
    """Get prompt configuration"""
    try:

        config_service = get_service("config")
        prompt_config = config_service.get_prompt_config()

        return jsonify(prompt_config), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get prompt config error: {str(e)}")
        return make_error_response("CONFIG_NOT_FOUND", "取得 Prompt 配置失敗", status_code=500)


@config_bp.route('/config/prompt', methods=['POST'])
def update_prompt_config():
    """Update prompt configuration"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:

        if not data:
            raise ValidationError("INVALID_PARAMETER", "缺少 Prompt 配置")


        config_service = get_service("config")
        config = config_service.update_prompt_config(data)

        return jsonify({
            "status": "success",
            "message": "Prompt 配置已更新",
            "config": config
        }), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Update prompt config error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "更新 Prompt 配置失敗", status_code=500)


# ==================== Storage Address ====================

@config_bp.route('/config/storage-address', methods=['GET'])
@config_bp.route('/storage-address', methods=['GET'])
def get_storage_address():
    """Get storage address"""
    try:

        config_service = get_service("config")
        result = config_service.get_storage_address()

        return jsonify(result), 200

    except Exception as e:
        log_error(f"Get storage address error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得儲存路徑失敗", status_code=500)


@config_bp.route('/config/storage-address', methods=['POST'])
@config_bp.route('/storage-address', methods=['POST'])
def update_storage_address():
    """Update storage address"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        path = data.get("path")


        config_service = get_service("config")
        result = config_service.update_storage_address(path)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Update storage address error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "更新儲存路徑失敗", status_code=500)


@config_bp.route('/validate-path', methods=['POST'])
def validate_path():
    """Validate if path is writable"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        path = data.get("path")


        config_service = get_service("config")
        result = config_service.validate_path(path)

        return jsonify(result), 200

    except Exception as e:
        log_error(f"Validate path error: {str(e)}")
        return jsonify({"valid": False, "message": f"驗證失敗: {str(e)}"}), 500


# ==================== Sentence Database ====================

@config_bp.route('/sentence-db', methods=['GET'])
def get_sentences():
    """Get all sentences for category"""
    try:
        category = request.args.get('category', 'high_risk')


        config_service = get_service("config")
        sentences = config_service.get_all_sentences(category)

        return jsonify({"sentences": sentences, "category": category}), 200

    except Exception as e:
        log_error(f"Get sentences error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得句子失敗", status_code=500)


@config_bp.route('/sentence-db', methods=['POST'])
def add_sentence():
    """Add sentence to category"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        category = data.get("category")
        sentence = data.get("sentence")


        config_service = get_service("config")
        result = config_service.add_sentence(category, sentence)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Add sentence error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "新增句子失敗", status_code=500)


@config_bp.route('/sentence-db', methods=['DELETE'])
def delete_sentence():
    """Delete sentence from category"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        category = data.get("category")
        sentence = data.get("sentence")


        config_service = get_service("config")
        result = config_service.delete_sentence(category, sentence)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Delete sentence error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "刪除句子失敗", status_code=500)


@config_bp.route('/sentence-db', methods=['PUT'])
def update_sentence():
    """Update sentence in category"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        category = data.get("category")
        old_sentence = data.get("old_sentence")
        new_sentence = data.get("new_sentence")


        config_service = get_service("config")
        result = config_service.update_sentence(category, old_sentence, new_sentence)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Update sentence error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "更新句子失敗", status_code=500)


# ==================== Risk Sentences Management (New API) ====================

@config_bp.route('/config/risk-sentences', methods=['GET'])
def get_risk_sentences():
    """
    Get risk sentences for category

    Query params:
        category: high_risk | escalate | multi_user (default: high_risk)

    Returns:
        {
            "category": "high_risk",
            "sentences": ["sentence1", "sentence2", ...]
        }
    """
    try:
        category = request.args.get('category', 'high_risk')

        config_service = get_service("config")
        sentences = config_service.get_all_sentences(category)

        return jsonify({
            "category": category,
            "sentences": sentences
        }), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get risk sentences error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得風險語句失敗", status_code=500)


@config_bp.route('/config/risk-sentences', methods=['POST'])
def add_risk_sentence():
    """
    Add risk sentence

    Request Body:
        {
            "category": "high_risk",
            "sentence": "system failure"
        }

    Returns:
        {
            "status": "success",
            "message": "語句已新增"
        }
    """
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        category = data.get("category")
        sentence = data.get("sentence")

        if not category or not sentence:
            raise ValidationError("INVALID_PARAMETER", "缺少必要參數")

        config_service = get_service("config")
        result = config_service.add_sentence(category, sentence)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Add risk sentence error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "新增語句失敗", status_code=500)


@config_bp.route('/config/risk-sentences', methods=['DELETE'])
def delete_risk_sentence():
    """
    Delete risk sentence

    Request Body:
        {
            "category": "high_risk",
            "sentence": "system failure"
        }

    Returns:
        {
            "status": "success",
            "message": "語句已刪除"
        }
    """
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        category = data.get("category")
        sentence = data.get("sentence")

        if not category or not sentence:
            raise ValidationError("INVALID_PARAMETER", "缺少必要參數")

        config_service = get_service("config")
        result = config_service.delete_sentence(category, sentence)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Delete risk sentence error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "刪除語句失敗", status_code=500)


@config_bp.route('/config/risk-sentences', methods=['PUT'])
def update_risk_sentence():
    """
    Update risk sentence

    Request Body:
        {
            "category": "high_risk",
            "old_sentence": "system failure",
            "new_sentence": "critical system failure"
        }

    Returns:
        {
            "status": "success",
            "message": "語句已更新"
        }
    """
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        category = data.get("category")
        old_sentence = data.get("old_sentence")
        new_sentence = data.get("new_sentence")

        if not category or not old_sentence or not new_sentence:
            raise ValidationError("INVALID_PARAMETER", "缺少必要參數")

        config_service = get_service("config")
        result = config_service.update_sentence(category, old_sentence, new_sentence)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Update risk sentence error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "更新語句失敗", status_code=500)


# ==================== GPT Prompts ====================

@config_bp.route('/gpt-prompts', methods=['GET'])
def get_gpt_prompts():
    """Get all GPT prompts"""
    try:

        config_service = get_service("config")
        prompts = config_service.get_all_prompts()

        return jsonify({"prompts": prompts}), 200

    except Exception as e:
        log_error(f"Get GPT prompts error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得 Prompts 失敗", status_code=500)


@config_bp.route('/gpt-prompts', methods=['POST'])
def add_gpt_prompt():
    """Add new GPT prompt"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        prompt_name = data.get("prompt_name")
        prompt_text = data.get("prompt_text")


        config_service = get_service("config")
        result = config_service.add_prompt(prompt_name, prompt_text)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Add GPT prompt error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "新增 Prompt 失敗", status_code=500)


@config_bp.route('/gpt-prompts', methods=['DELETE'])
def delete_gpt_prompt():
    """Delete GPT prompt"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        prompt_name = data.get("prompt_name")


        config_service = get_service("config")
        result = config_service.delete_prompt(prompt_name)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Delete GPT prompt error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "刪除 Prompt 失敗", status_code=500)


# ==================== GPT Prompt Map ====================

@config_bp.route('/gpt-prompt-map', methods=['GET'])
def get_gpt_prompt_map():
    """Get GPT prompt mapping"""
    try:

        config_service = get_service("config")
        prompt_map = config_service.get_prompt_map()

        return jsonify(prompt_map), 200

    except Exception as e:
        log_error(f"Get GPT prompt map error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得 Prompt 映射失敗", status_code=500)


@config_bp.route('/gpt-prompt-map', methods=['POST'])
def update_gpt_prompt_map():
    """Update GPT prompt mapping"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        config_service = get_service("config")
        result = config_service.update_prompt_map(data)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Update GPT prompt map error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "更新 Prompt 映射失敗", status_code=500)


# ==================== Folder Management ====================

@config_bp.route('/clear-folder', methods=['POST'])
def clear_folder():
    """Clear folder contents"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        folder_name = data.get("folder")


        config_service = get_service("config")
        result = config_service.clear_folder(folder_name)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Clear folder error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "清空資料夾失敗", status_code=500)


# ==================== Folder Tree Structure (Delete Confirmation Modal) ====================

@config_bp.route('/folder-tree', methods=['GET'])
def get_folder_tree():
    """
    Get folder tree structure for display in delete confirmation Modal

    Query params:
        folder: Folder path (required)
        depth: Expand depth (default: 1)

    Returns:
        {
            "name": "folder_name",
            "type": "directory",
            "children": [
                {"name": "file.txt", "type": "file", "size": 1024},
                {"name": "subfolder", "type": "directory", "expandable": True}
            ]
        }
    """
    try:
        folder = request.args.get('folder')
        depth = request.args.get('depth', 1, type=int)

        if not folder:
            raise ValidationError("INVALID_PARAMETER", "缺少必要參數: folder")

        config_service = get_service("config")
        result = config_service.get_folder_structure(folder, depth)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get folder tree error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得資料夾結構失敗", status_code=500)


@config_bp.route('/folder-tree-by-key', methods=['GET'])
def get_folder_tree_by_key():
    """
    Get folder tree structure using predefined folder key

    Query params:
        key: Folder key (required) - e.g., 'json_data', 'uploads', 'cache'
        depth: Expand depth (default: 1)

    Returns:
        Same structure as /folder-tree
    """
    try:
        key = request.args.get('key')
        depth = request.args.get('depth', 1, type=int)

        if not key:
            raise ValidationError("INVALID_PARAMETER", "缺少必要參數: key")

        config_service = get_service("config")
        result = config_service.get_folder_structure_by_key(key, depth)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get folder tree by key error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得資料夾結構失敗", status_code=500)


@config_bp.route('/folder-trees', methods=['POST'])
def get_multiple_folder_trees():
    """
    Get multiple folder tree structures (batch request for delete confirmation)

    Request Body:
        {
            "folders": ["json_data", "uploads", "excel_result_Unclustered"]
        }

    Returns:
        {
            "trees": [
                {"name": "json_data", "type": "directory", "children": [...]},
                {"name": "uploads", "type": "directory", "children": [...]},
                ...
            ]
        }
    """
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        folders = data.get("folders", [])
        depth = data.get("depth", 1)  # Accept depth parameter, default to 1

        if not folders:
            raise ValidationError("INVALID_PARAMETER", "缺少必要參數: folders")

        config_service = get_service("config")
        trees = []

        for folder in folders:
            try:
                tree = config_service.get_folder_structure(folder, depth=depth)
                trees.append(tree)
            except ValidationError:
                # Folder doesn't exist, create placeholder
                trees.append({
                    "name": folder,
                    "type": "directory",
                    "children": [],
                    "missing": True
                })

        return jsonify({"trees": trees}), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get multiple folder trees error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得資料夾結構失敗", status_code=500)


@config_bp.route('/delete-items', methods=['POST'])
def delete_selected_items():
    """
    Delete selected files and folders (for selective deletion feature)

    Request Body:
        {
            "items": [
                {"type": "file", "path": "json_data/test.json"},
                {"type": "directory", "path": "uploads/subfolder"}
            ]
        }

    Returns:
        {
            "status": "success",
            "deleted_count": 2,
            "failed_count": 0,
            "details": [
                {"path": "json_data/test.json", "status": "deleted"},
                {"path": "uploads/subfolder", "status": "deleted"}
            ]
        }
    """
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        if not data or not data.get('items'):
            raise ValidationError("INVALID_PARAMETER", "缺少必要參數: items")

        items = data.get('items', [])
        if not items:
            raise ValidationError("INVALID_PARAMETER", "items 列表不能為空")

        config_service = get_service("config")
        result = config_service.delete_items(items)

        # Return 400 if all items failed due to security violations
        if result['deleted_count'] == 0 and result['failed_count'] > 0:
            # Check if all failures are security violations
            all_security = all(
                'security' in d.get('error', '').lower()
                for d in result['details']
                if d.get('error')
            )
            if all_security:
                return make_error_response(
                    "SECURITY_VIOLATION",
                    "路徑不安全，操作被拒絕",
                    status_code=400
                )

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Delete items error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "刪除項目失敗", status_code=500)
