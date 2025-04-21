import aiohttp
import asyncio
import hashlib
import json
import os
from datetime import datetime
import numpy as np
import re
import time
from typing import Dict, Iterable, List, Optional, Tuple
from dotenv import load_dotenv
from utils.ollama_client import (
    generate_text as local_ollama_generate_text,
    chat as local_ollama_chat,
    OllamaConfigurationError as LocalOllamaConfigurationError,
    OllamaRequestError as LocalOllamaRequestError,
)
from utils import ollama_cloud_client
from utils.ollama_cloud_client import (
    CloudOllamaConfigurationError,
    CloudOllamaRequestError,
)
from types import SimpleNamespace
from core.config_loader import load_config
_SentenceTransformerStub = None
_cached_is_actionable_resolution = None

try:
    from sentence_transformers import SentenceTransformer, util  # type: ignore
except Exception:  # pragma: no cover - allow mac/linux without torch
    SentenceTransformer = None

    class _SentenceTransformerStub:
        def __init__(self, *args, **kwargs):
            pass

        def encode(self, text, **kwargs):
            array = np.atleast_1d(text)
            if isinstance(text, list):
                length = len(text)
            else:
                length = 1
            return np.zeros((length, 384), dtype=np.float32)

    def _cos_sim(a, b):
        a = np.atleast_2d(np.asarray(a, dtype=np.float32))
        b = np.atleast_2d(np.asarray(b, dtype=np.float32))
        a_norm = np.linalg.norm(a, axis=1, keepdims=True)
        b_norm = np.linalg.norm(b, axis=1, keepdims=True)
        # 避免除以 0
        a_norm[a_norm == 0] = 1e-8
        b_norm[b_norm == 0] = 1e-8
        return (a @ b.T) / (a_norm * b_norm)

    util = SimpleNamespace(cos_sim=_cos_sim)
else:
    _SentenceTransformerStub = None


def _get_is_actionable_resolution():
    """Lazy loader to avoid importing heavy SmartScoring on unsupported platforms."""
    global _cached_is_actionable_resolution
    if _cached_is_actionable_resolution is None:
        try:
            from SmartScoring import is_actionable_resolution as scorer
        except Exception:
            def scorer(*args, **kwargs):  # pragma: no cover - fallback branch
                return False
        _cached_is_actionable_resolution = scorer
    return _cached_is_actionable_resolution


# 載入環境變數
load_dotenv()

# Load configuration from centralized config
_config = load_config()

POWERAUTOMATEANALYSIS_URL = os.getenv("POWERAUTOMATEANALYSIS_URL")
MAX_CONCURRENCY = 10

# Phase 12 Emergent Fix: AI timeout reduced from 360s to 60s
# Long timeouts block Flask workers, causing system-wide unavailability
AI_TIMEOUT = 60

# LLM character limits (loaded from config)
CHAR_LIMIT_OLLAMA_RESOLUTION = _config.get(
    "CHAR_LIMIT_OLLAMA_RESOLUTION", 16000)
CHAR_LIMIT_OLLAMA_SUMMARY = _config.get("CHAR_LIMIT_OLLAMA_SUMMARY", 16000)
CHAR_LIMIT_AIBUILDER_RESOLUTION = _config.get(
    "CHAR_LIMIT_AIBUILDER_RESOLUTION", 128000)
CHAR_LIMIT_AIBUILDER_SUMMARY = _config.get(
    "CHAR_LIMIT_AIBUILDER_SUMMARY", 128000)

DEFAULT_MODEL_SOLUTION = "command-r7b:latest"
DEFAULT_MODEL_SUMMARY = "command-r7b:latest"

cache_hit_count_resolution = 0
cache_total_queries_resolution = 0
cache_hit_count_summary = 0
cache_total_queries_summary = 0


PA_MAX_CONCURRENCY = 50  # 你想要同時送幾筆 request
pa_semaphore = asyncio.Semaphore(PA_MAX_CONCURRENCY)
semaphore = asyncio.Semaphore(MAX_CONCURRENCY)


def generate_with_ollama_fallback(
    prompt: str,
    *,
    model: Optional[str] = None,
    system: Optional[str] = None,
    options: Optional[Dict[str, object]] = None,
) -> str:
    """
    三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama
    """
    # 1️⃣ 第一層：AI Builder (Power Automate)
    powerautomate_url = os.getenv("POWERAUTOMATEANALYSIS_URL")
    if powerautomate_url:
        try:
            import aiohttp
            import asyncio

            async def _call_ai_builder():
                async with aiohttp.ClientSession() as session:
                    payload = {"template": prompt, "userInput": ""}
                    async with session.post(powerautomate_url, json=payload, timeout=AI_TIMEOUT) as resp:
                        if resp.status == 200:
                            result = await resp.json()
                            return result.get("response", "").strip()
                return None

            try:
                loop = asyncio.get_event_loop()
                reply = loop.run_until_complete(_call_ai_builder())
                if reply:
                    print("✅ [AI Builder] 成功回應")
                    return reply
            except RuntimeError:
                # 如果事件循环已在运行，使用同步方式
                import requests
                payload = {"template": prompt, "userInput": ""}
                res = requests.post(powerautomate_url, json=payload, timeout=AI_TIMEOUT)
                if res.status_code == 200:
                    reply = res.json().get("response", "").strip()
                    if reply:
                        print("✅ [AI Builder] 成功回應")
                        return reply
        except Exception as exc:
            print(f"⚠️ [AI Builder] 失敗：{exc}")
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama（自動使用 OLLAMA_DEFAULT_MODEL）
    try:
        response = ollama_cloud_client.generate_text(
            prompt=prompt,
            # 不傳 model 參數，讓雲端客戶端使用配置的默認模型 (gpt-oss:120b)
            system=system,
            options=options,
            stream=False,
        )
        if isinstance(response, str) and response.strip():
            print("✅ [雲端 Ollama] 成功回應")
            return response.strip()
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] 失敗：{exc}")
    except Exception as exc:  # pragma: no cover
        print(f"❌ [雲端 Ollama] 異常：{exc}")

    # 3️⃣ 第三層：本地 Ollama（自動使用 OLLAMA_LOCAL_MODEL）
    try:
        local_response = local_ollama_generate_text(
            prompt=prompt,
            # 不傳 model 參數，讓本地客戶端使用配置的默認模型 (llama3.2:latest)
            options=options,
        )
        if local_response:
            print("✅ [本地 Ollama] 成功回應")
        return (local_response or "").strip()
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        print(f"⚠️ [本地 Ollama] 失敗：{exc}")
    except Exception as exc:  # pragma: no cover
        print(f"❌ [本地 Ollama] 異常：{exc}")
    return ""


def chat_with_ollama_fallback(
    messages: Iterable[Dict[str, str]],
    *,
    model: Optional[str] = None,
) -> str:
    """Chat 端點的雲端→本地 fallback。"""
    try:
        response = ollama_cloud_client.chat(
            messages, model=model, stream=False)
        if isinstance(response, str) and response.strip():
            return response.strip()
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        pass
    except Exception as exc:  # pragma: no cover
        print(f"❌ [Cloud Ollama] Chat unexpected error: {exc}")

    try:
        local = local_ollama_chat(
            _ensure_chat_messages(messages),
            model=model,
        )
        message = local.get("message") if isinstance(local, dict) else {}
        text = ""
        if isinstance(message, dict):
            text = message.get("content", "")
        elif isinstance(local, dict):
            text = local.get("response", "")
        return (text or "").strip()
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        pass
    except Exception as exc:  # pragma: no cover
        print(f"❌ [Local Ollama] Chat unexpected error: {exc}")
    return ""


def _ensure_chat_messages(
        messages: Iterable[Dict[str, str]]) -> List[Dict[str, str]]:
    normalized = []
    for message in messages:
        normalized.append(
            {
                "role": message.get("role", "user"),
                "content": message.get("content", ""),
            }
        )
    return normalized


# ✅ 快取儲存位置 (loaded from config)
CACHE_DIR = _config.get("CACHE_DIR", "cache")
CACHE_FILE_RESOLUTION = _config.get(
    "CACHE_FILE_RESOLUTION",
    os.path.join(CACHE_DIR, "semantic_cache_resolution.json")
)
CACHE_FILE_SUMMARY = _config.get(
    "CACHE_FILE_SUMMARY",
    os.path.join(CACHE_DIR, "semantic_cache_summary.json")
)
# ✅ 快取大小限制與閾值 (loaded from config)
MAX_CACHE_SIZE = _config.get("MAX_CACHE_SIZE", 3000)
SEMANTIC_CACHE_THRESHOLD = _config.get("SEMANTIC_CACHE_THRESHOLD", 0.92)

# 統計用變數
cache_hit_count = 0
cache_total_queries = 0

# ✅ 確保資料夾存在
os.makedirs(CACHE_DIR, exist_ok=True)

# ✅ 載入語意模型
if SentenceTransformer is not None:
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
else:
    embedding_model = _SentenceTransformerStub()

# ✅ 載入快取資料
if os.path.exists(CACHE_FILE_RESOLUTION):
    with open(CACHE_FILE_RESOLUTION, "r", encoding="utf-8") as f:
        semantic_cache_resolution = json.load(f)
else:
    semantic_cache_resolution = []

if os.path.exists(CACHE_FILE_SUMMARY):
    with open(CACHE_FILE_SUMMARY, "r", encoding="utf-8") as f:
        semantic_cache_summary = json.load(f)
else:
    semantic_cache_summary = []


def clean_text(text):
    return re.sub(r"[\x00-\x1f\x7f-\x9f]", "", text)  # 去除控制符號（emoji 可保留）

# ✅ 產生 hash key 用於完全比對


def make_hash(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


# ✅ 語意快取查詢（含文字 hash + cosine）
def find_semantic_cache(text, kind="resolution", threshold=None, source_id=""):
    global cache_hit_count_resolution, cache_total_queries_resolution
    global cache_hit_count_summary, cache_total_queries_summary

    key = make_hash(text)

    if threshold is None:
        threshold = SEMANTIC_CACHE_THRESHOLD

    if kind == "resolution":
        cache = semantic_cache_resolution
        cache_total_queries_resolution += 1
    elif kind == "summary":
        cache = semantic_cache_summary
        cache_total_queries_summary += 1
    else:
        raise ValueError(
            "Unknown cache kind: must be 'resolution' or 'summary'")

    for item in cache:
        if item.get("hash") == key:
            if item["response"] == "（AI 擷取失敗）":
                return None
            if kind == "resolution":
                cache_hit_count_resolution += 1
            elif kind == "summary":
                cache_hit_count_summary += 1
            return item["response"]

    if len(cache) == 0:
        return None

    try:
        query_vec = embedding_model.encode(text).astype(np.float32)
        all_vecs = np.array([item['embedding']
                            for item in cache], dtype=np.float32)
        similarities = util.cos_sim(query_vec, all_vecs).flatten()
    except Exception as e:
        print(f"❌ [Cache:{kind}] 語意比對時發生錯誤（{source_id}）：{e}")
        return None

    best_idx = int(np.argmax(similarities))
    if similarities[best_idx] > threshold:
        response = cache[best_idx]["response"]
        if response == "（AI 擷取失敗）":
            return None
        if kind == "resolution":
            cache_hit_count_resolution += 1
        elif kind == "summary":
            cache_hit_count_summary += 1
        return response

    return None


# ✅ 儲存新的快取紀錄
def add_to_semantic_cache(text, response, kind="resolution"):
    key = make_hash(text)
    emb = embedding_model.encode(text).tolist()

    if kind == "resolution":
        cache = semantic_cache_resolution
        cache_file = CACHE_FILE_RESOLUTION
    elif kind == "summary":
        cache = semantic_cache_summary
        cache_file = CACHE_FILE_SUMMARY
    else:
        raise ValueError(
            "Unknown cache kind: must be 'resolution' or 'summary'")

    cache.append({
        "hash": key,
        "input": text,
        "embedding": emb,
        "response": response,
        "createdAt": datetime.now().isoformat()
    })
    if len(cache) > MAX_CACHE_SIZE:
        cache.pop(0)
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


# 主功能：從段落中抽出解決建議句（含空值與快取）

def get_gpt_prompt_and_model(task="solution"):
    MAP_PATH = os.path.join("gpt_data", "gpt_prompt_map.json")
    try:
        with open(MAP_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
        if config.get(task):
            prompt = config[task].get("prompt") or ""
            model = config[task].get("model") or ""
            # 檢查是否 prompt/model 缺失
            if not prompt or not model:
                pass
            return prompt, model
        else:
            pass
    except Exception as e:
        print(f"❌ [PromptMap] 讀取 {task} 設定失敗：{e}")
    # 回傳預設值
    if task == "solution":
        return "請從以下段落提取一個具體的行動建議", DEFAULT_MODEL_SOLUTION
    elif task == "ai_summary":
        return "請用一句話描述事件是什麼", DEFAULT_MODEL_SUMMARY
    else:
        return "", ""


async def extract_resolution_suggestion(
        text, model=DEFAULT_MODEL_SOLUTION, source_id=""):
    if not isinstance(text, str) or not text.strip():
        return "（無原始描述）"

    ALWAYS_ANALYZE = True
    if not ALWAYS_ANALYZE and not _get_is_actionable_resolution()(text):
        return "（未偵測到具體解法語氣，略過分析）"

    # 讀取目前的 prompt 與 model 設定
    custom_prompt, custom_model = get_gpt_prompt_and_model("solution")
    model = model or custom_model

    text_trimmed = text.strip()[:CHAR_LIMIT_OLLAMA_RESOLUTION]

    # ✅ 這裡加 kind
    cached = find_semantic_cache(
        text_trimmed,
        kind="resolution",
        source_id=source_id)
    if cached:
        return cached

    prompt = f"{custom_prompt}\n---\n{text_trimmed}"
    max_retry = 5
    retry_count = 0

    while retry_count < max_retry:
        try:
            result = await call_ollama_model_async(prompt, model)
            if result and "擷取失敗" not in result and "未偵測" not in result:
                # ✅ 這裡加 kind
                add_to_semantic_cache(text_trimmed, result, kind="resolution")
                return result
        except Exception as e:
            pass
        retry_count += 1
        await asyncio.sleep(2)

    return "（AI (擷取解決建議)擷取失敗）"
# 主功能：擷取問題摘要（同樣支援 source_id）


async def extract_problem_with_custom_prompt(text, model=None, source_id=""):
    if not isinstance(text, str) or not text.strip():
        return "（無原始描述）"

    # 讀取目前的 prompt 與 model 設定
    custom_prompt, custom_model = get_gpt_prompt_and_model("ai_summary")
    model = model or custom_model

    text_trimmed = text.strip()[:CHAR_LIMIT_OLLAMA_SUMMARY]


    # ✅ 查詢 summary cache
    cached = find_semantic_cache(
        text_trimmed,
        kind="summary",
        source_id=source_id)
    if cached:
        return cached

    prompt = f"{custom_prompt}\n---\n{text_trimmed}"
    max_retry = 5
    retry_count = 0

    while retry_count < max_retry:
        try:
            result = await call_ollama_model_async(prompt, model)
            if result and "擷取失敗" not in result and "未偵測" not in result:
                # ✅ 儲存進 summary cache
                add_to_semantic_cache(text_trimmed, result, kind="summary")
                return result
        except Exception as e:
            pass
        retry_count += 1
        await asyncio.sleep(2)

    return "（AI (擷取問題摘要)擷取失敗）"


# 📊 快取命中率報告
def print_cache_report():
    if cache_total_queries_resolution == 0:
        pass
    else:
        ratio = cache_hit_count_resolution / cache_total_queries_resolution * 100

    if cache_total_queries_summary == 0:
        pass
    else:
        ratio = cache_hit_count_summary / cache_total_queries_summary * 100


# 🔧 非同步呼叫本地 Ollama API
async def call_ollama_model_async(
        prompt, model="command-r7b:latest", timeout=600):

    async with semaphore:
        loop = asyncio.get_running_loop()

        def _invoke():
            try:
                return local_ollama_generate_text(prompt=prompt, model=model)
            except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
                raise RuntimeError(str(exc)) from exc

        result = await loop.run_in_executor(None, _invoke)
        return (result or "").strip()


# === 三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama ===

async def _analyze_with_cloud_ollama(
    resolution_text: str,
    summary_text: str,
    source_id: str = "",
) -> Tuple[str, str]:
    loop = asyncio.get_running_loop()

    def _invoke():
        payload = json.dumps(
            {
                "resolution": resolution_text,
                "summary": summary_text,
            },
            ensure_ascii=False,
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a cloud-hosted AI assistant. "
                    "Summarize the resolution steps and the problem statement "
                    "using the JSON format: "
                    '{"solution": "...", "summary": "..." }. '
                    "Do not add extra fields."
                ),
            },
            {
                "role": "user",
                "content": payload,
            },
        ]
        response = ollama_cloud_client.chat(messages, stream=False)
        if not isinstance(response, str) or not response.strip():
            raise CloudOllamaRequestError(
                "Cloud Ollama returned empty response.")
        try:
            data = json.loads(response)
        except json.JSONDecodeError as exc:
            raise CloudOllamaRequestError(
                "Cloud Ollama returned invalid JSON.") from exc
        solution = (data.get("solution") or "").strip()
        summary = (data.get("summary") or data.get("problem") or "").strip()
        return solution, summary

    return await loop.run_in_executor(None, _invoke)


# 主功能：分析解決建議與問題摘要，三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama
async def analyze_with_ai_builder_then_fallback(
        resolution_text, summary_input, source_id=""):
    """
    三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama
    分析解決建議與問題摘要
    """
    if not resolution_text.strip() and not summary_input.strip():
        return "（無原始描述）", "（無原始描述）"

    res_trimmed = clean_text(resolution_text.strip())[
        :CHAR_LIMIT_AIBUILDER_RESOLUTION]
    sum_trimmed = clean_text(summary_input.strip())[
        :CHAR_LIMIT_AIBUILDER_SUMMARY]

    custom_solution_prompt, custom_solution_model = get_gpt_prompt_and_model(
        "solution")
    custom_summary_prompt, custom_summary_model = get_gpt_prompt_and_model(
        "ai_summary")

    # 1️⃣ 第一層：AI Builder (Power Automate)
    if POWERAUTOMATEANALYSIS_URL:
        MAX_RETRY = 5
        for attempt in range(1, MAX_RETRY + 1):
            try:
                async with pa_semaphore:
                    async with aiohttp.ClientSession() as session:
                        async with session.post(
                            POWERAUTOMATEANALYSIS_URL,
                            json={
                                "resolution": res_trimmed,
                                "summary": sum_trimmed,
                                "solutionPrompt": custom_solution_prompt,
                                "summaryPrompt": custom_summary_prompt
                            },
                            timeout=AI_TIMEOUT
                        ) as response:
                            if response.status == 200:
                                try:
                                    result = json.loads(await response.text())
                                    solution = result.get("solution", "").strip()
                                    summary = result.get("problem", "").strip()
                                    if solution and summary:
                                        print(f"✅ [AI Builder] 分析成功（{source_id}）")
                                        add_to_semantic_cache(
                                            res_trimmed, solution, kind="resolution")
                                        add_to_semantic_cache(
                                            sum_trimmed, summary, kind="summary")
                                        return solution, summary
                                except Exception:
                                    continue
            except Exception as e:
                print(f"⚠️ [AI Builder] 嘗試 {attempt}/{MAX_RETRY} 失敗：{e}")
            await asyncio.sleep(2)
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama
    try:
        cloud_solution, cloud_summary = await _analyze_with_cloud_ollama(
            res_trimmed,
            sum_trimmed,
            source_id,
        )
        if cloud_solution and cloud_summary:
            print(f"✅ [雲端 Ollama] 分析成功（{source_id}）")
            add_to_semantic_cache(
                res_trimmed,
                cloud_solution,
                kind="resolution")
            add_to_semantic_cache(sum_trimmed, cloud_summary, kind="summary")
            return cloud_solution, cloud_summary
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] 失敗（{source_id}）：{exc}")
    except Exception as exc:  # pragma: no cover
        print(f"❌ [雲端 Ollama] 異常（{source_id}）：{exc}")

    # 3️⃣ 第三層：本地 Ollama
    try:
        ai_suggestion, ai_summary = await asyncio.gather(
            extract_resolution_suggestion(
                res_trimmed, source_id=source_id + "-sol"),
            extract_problem_with_custom_prompt(
                sum_trimmed, source_id=source_id + "-sum")
        )
        if ai_suggestion and ai_summary:
            print(f"✅ [本地 Ollama] 分析成功（{source_id}）")
        add_to_semantic_cache(res_trimmed, ai_suggestion, kind="resolution")
        add_to_semantic_cache(sum_trimmed, ai_summary, kind="summary")
        return ai_suggestion, ai_summary
    except Exception as e:
        print(f"❌ [本地 Ollama] 分析失敗（{source_id}）：{e}")
        return "（AI 擷取失敗）", "（AI 擷取失敗）"
