"""
Chat Routes Blueprint
RAG 對話路由

Handles:
- RAG chat queries
- Chat session management
- Chat history

Following Linus philosophy:
- Simple: Basic routing first, business logic in Week 2
- No breaking changes: Keep same API
"""

import json
import queue
import threading
from datetime import datetime
from flask import Blueprint, request, jsonify, render_template, Response, stream_with_context
from core import ValidationError, make_error_response, log_info, log_error, get_service
from api import get_json_or_400


# ==================== Blueprint Definition ====================

chat_bp = Blueprint('chat', __name__)


# ==================== Routes ====================

@chat_bp.route('/chat_ui', methods=['GET'])
def chat_ui():
    """Render chat UI page"""
    return render_template('chat.html')


@chat_bp.route('/chat', methods=['POST'])
@chat_bp.route('/chat/query', methods=['POST'])
def chat_with_model():
    """
    Chat with RAG model

    Request:
        {
            "query": "User query",
            "chat_id": "session_id",
            "chat_title": "Session title"
        }

    Response:
        {
            "answer": "AI response",
            "sources": [...]
        }

    Note: Business logic will be moved to RAGService in Week 2
    """
    # Phase 12: JSON validation (silent=True allows empty body for backward compatibility)
    data = get_json_or_400(silent=True)

    try:
        query = (data.get("query") or data.get("message") or "").strip()
        chat_id = data.get("chat_id") or data.get("chatId") or ""
        chat_title = data.get("chat_title") or data.get("chatTitle") or ""

        if not query:
            raise ValidationError("INVALID_PARAMETER", "查詢內容不能為空")

        log_info(f"Chat query: {query[:50]}... (session: {chat_id})")

        # Use RAGService for RAG queries (不再回調gptChat.py)

        rag_service = get_service("rag")
        answer_data = rag_service.query(query, chat_id, chat_title)
        if "reply" not in answer_data and "answer" in answer_data:
            answer_data["reply"] = answer_data.get("answer")

        return jsonify(answer_data), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, e.details, e.status_code)
    except Exception as e:
        log_error(f"Chat error: {str(e)}", exc_info=True)
        return make_error_response("AI_SERVICE_ERROR", f"查詢失敗: {str(e)}", status_code=500)


@chat_bp.route('/chat-history-list', methods=['GET'])
@chat_bp.route('/chat/sessions', methods=['GET'])
def chat_history_list():
    """List all chat sessions with pagination and filters"""
    try:
        rag_service = get_service("rag")

        # Get query parameters
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        title_filter = request.args.get('title', '', type=str)
        date_start = request.args.get('date_start', '', type=str)
        date_end = request.args.get('date_end', '', type=str)

        # Parameter validation
        if page < 1:
            page = 1
        page_size = min(max(page_size, 1), 100)  # Limit to 1-100

        # Call service
        result = rag_service.list_sessions(
            page=page,
            page_size=page_size,
            title_filter=title_filter,
            date_start=date_start,
            date_end=date_end
        )

        return jsonify({
            "status": "success",
            "sessions": result['items'],
            "pagination": {
                "current_page": result['current_page'],
                "total_pages": result['total_pages'],
                "total_count": result['total_count'],
                "page_size": page_size
            }
        }), 200

    except Exception as e:
        log_error(f"List chat history error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得會話列表失敗", status_code=500)


@chat_bp.route('/chat-history/<chat_id>', methods=['GET'])
def get_chat_history(chat_id):
    """Get specific chat session history"""
    try:

        rag_service = get_service("rag")
        session_data = rag_service.get_session(chat_id)

        return jsonify(session_data), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Get chat history error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "取得會話記錄失敗", status_code=500)


@chat_bp.route('/rename-chat', methods=['POST'])
def rename_chat():
    """Rename chat session"""
    # Phase 12: JSON validation before try block
    data = get_json_or_400()

    try:
        chat_id = data.get("chat_id")
        new_title = data.get("new_title", "").strip()

        if not chat_id or not new_title:
            raise ValidationError("INVALID_PARAMETER", "會話 ID 和新標題不能為空")


        rag_service = get_service("rag")
        result = rag_service.rename_session(chat_id, new_title)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Rename chat error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "重新命名失敗", status_code=500)


@chat_bp.route('/delete-chat/<chat_id>', methods=['DELETE'])
def delete_chat(chat_id):
    """Delete chat session"""
    try:

        rag_service = get_service("rag")
        result = rag_service.delete_session(chat_id)

        return jsonify(result), 200

    except ValidationError as e:
        return make_error_response(e.code, e.message, status_code=e.status_code)
    except Exception as e:
        log_error(f"Delete chat error: {str(e)}")
        return make_error_response("INTERNAL_SERVER_ERROR", "刪除會話失敗", status_code=500)


# ==================== SSE Streaming Endpoint ====================

@chat_bp.route('/chat/stream', methods=['GET'])
def chat_stream():
    """
    SSE endpoint for chat with real-time fallback status

    Query Parameters:
        query: User query text
        chat_id: Chat session ID
        chat_title: Optional session title
        preferred_provider: 'auto' | 'ai_builder' | 'cloud_ollama' | 'local_ollama'
        preferred_model: Model identifier

    SSE Events:
        event: status
        data: {"provider": "...", "status": "trying|failed|success", "message": "..."}

        event: complete
        data: {"answer": "...", "active_provider": "...", "active_model": "...", "fallback_chain": [...]}

        event: error
        data: {"code": "...", "message": "..."}
    """
    query = request.args.get('query', '').strip()
    chat_id = request.args.get('chat_id', '')
    chat_title = request.args.get('chat_title', '')
    preferred_provider = request.args.get('preferred_provider', 'auto')
    preferred_model = request.args.get('preferred_model', 'auto')

    if not query:
        error_data = json.dumps({
            'code': 'INVALID_PARAMETER',
            'message': '查詢內容不能為空'
        }, ensure_ascii=False)
        return Response(
            f"event: error\ndata: {error_data}\n\n",
            mimetype='text/event-stream',
            status=400
        )

    # Thread-safe queue for SSE events
    event_queue = queue.Queue()
    fallback_chain = []

    def status_callback(
        provider: str,
        status: str,
        message: str,
        step: str = None,
        step_label: str = None,
        step_index: int = None,
        total_steps: int = None,
        parent_step: str = None,
        is_substep: bool = False
    ):
        """
        Called by RAG service during fallback process.
        Pushes events to queue instead of yielding (callback runs in main thread).

        Args:
            provider: Provider name ('ai_builder', 'cloud_ollama', 'local_ollama', or None for step_failed)
            status: 'trying' | 'success' | 'failed' | 'step_failed'
            message: Human-readable status message
            step: Step identifier (e.g., 'classification', 'rewrite')
            step_label: Human-readable step label
            step_index: Current step number (1-based)
            total_steps: Estimated total steps
            parent_step: Parent step identifier for hierarchical display (e.g., 'tool_select')
            is_substep: Whether this is a substep under a parent step
        """
        nonlocal fallback_chain
        timestamp = datetime.now().isoformat()

        if status == 'trying':
            fallback_chain.append({
                'provider': provider,
                'status': 'trying',
                'timestamp': timestamp,
                'step': step
            })
        elif status in ('failed', 'success'):
            # Update the last entry for this provider
            for entry in reversed(fallback_chain):
                if entry['provider'] == provider and entry.get('step') == step:
                    entry['status'] = status
                    break

        event_data = json.dumps({
            'step': step,
            'step_label': step_label,
            'step_index': step_index,
            'total_steps': total_steps,
            'provider': provider,
            'status': status,
            'message': message,
            'parent_step': parent_step,
            'is_substep': is_substep
        }, ensure_ascii=False)
        event_queue.put(('status', event_data))

    def run_query():
        """Run the RAG query in a separate thread"""
        try:
            rag_service = get_service("rag")
            result = rag_service.query_with_status(
                query_text=query,
                chat_id=chat_id,
                chat_title=chat_title,
                preferred_provider=preferred_provider,
                preferred_model=preferred_model,
                status_callback=status_callback
            )

            complete_data = json.dumps({
                'answer': result.get('answer', ''),
                'sources': result.get('sources', []),
                'chat_id': result.get('chat_id', chat_id),
                'active_provider': result.get('active_provider'),  # None if all failed
                'active_model': result.get('active_model'),
                'error_step': result.get('error_step'),  # Step where failure occurred
                'fallback_chain': fallback_chain
            }, ensure_ascii=False)
            event_queue.put(('complete', complete_data))

        except ValidationError as e:
            error_data = json.dumps({
                'code': e.code,
                'message': e.message
            }, ensure_ascii=False)
            event_queue.put(('error', error_data))

        except Exception as e:
            log_error(f"Chat stream error: {str(e)}", exc_info=True)
            error_data = json.dumps({
                'code': 'AI_SERVICE_ERROR',
                'message': f'查詢失敗: {str(e)}'
            }, ensure_ascii=False)
            event_queue.put(('error', error_data))

        finally:
            # Signal end of stream
            event_queue.put((None, None))

    def generate():
        # Start query processing in background thread
        query_thread = threading.Thread(target=run_query, daemon=True)
        query_thread.start()

        try:
            # Yield events from queue as they arrive
            while True:
                try:
                    event_type, event_data = event_queue.get(timeout=30)  # 30 second timeout for keepalive

                    if event_type is None:
                        # End of stream
                        break

                    yield f"event: {event_type}\ndata: {event_data}\n\n"

                    if event_type in ('complete', 'error'):
                        break

                except queue.Empty:
                    # Timeout - send keepalive and continue
                    yield f": keepalive\n\n"

        except GeneratorExit:
            # Client disconnected - clean up resources
            log_info("SSE client disconnected, cleaning up...")
            # daemon thread will automatically terminate

        finally:
            # Ensure queue is drained to prevent memory leaks
            while not event_queue.empty():
                try:
                    event_queue.get_nowait()
                except queue.Empty:
                    break

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


# ==================== Local Ollama Models Endpoint ====================

@chat_bp.route('/local-ollama/models', methods=['GET'])
def get_local_ollama_models():
    """
    Get list of locally installed Ollama models

    Response:
        {
            "status": "success",
            "models": [
                {"name": "llama3.2:latest", "size": 2048000000, "modified_at": "..."},
                ...
            ]
        }
    """
    try:
        import requests
        from core.config_loader import ConfigLoader

        config = ConfigLoader().get_local_ollama_config()
        base_url = config.get("base_url", "http://127.0.0.1:11434").rstrip("/")

        # Call Ollama API to get model list
        response = requests.get(f"{base_url}/api/tags", timeout=10)

        if response.status_code == 200:
            data = response.json()
            models = data.get('models', [])

            # Format the response
            formatted_models = []
            for model in models:
                formatted_models.append({
                    'name': model.get('name', ''),
                    'size': model.get('size', 0),
                    'modified_at': model.get('modified_at', ''),
                    'digest': model.get('digest', '')[:12] if model.get('digest') else ''
                })

            return jsonify({
                'status': 'success',
                'models': formatted_models
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': f'Ollama API returned status {response.status_code}',
                'models': []
            }), 200  # Return 200 with error info for graceful degradation

    except requests.exceptions.ConnectionError:
        log_info("Local Ollama not running or not accessible")
        return jsonify({
            'status': 'unavailable',
            'message': 'Local Ollama is not running',
            'models': []
        }), 200

    except Exception as e:
        log_error(f"Error fetching local Ollama models: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'models': []
        }), 200
