import os
import pickle
import faiss
import json
import numpy as np
import nest_asyncio

# Apply nest_asyncio to allow nested event loops
# This fixes "Event loop is closed" error in Flask + AutoGen environment
nest_asyncio.apply()

from sentence_transformers import SentenceTransformer
import pandas as pd
import matplotlib.pyplot as plt
import re
import io
import base64
import sqlite3
import requests
from agents.sql_agent import SQLAgent
from agents.semantic_agent import SemanticAgent
from agents.hybridquery_agent import HybridQueryAgent
from typing import Optional
from repositories import FAISSRepository
import hashlib
from autogen_core.tools import FunctionTool
from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.ollama import OllamaChatCompletionClient
from core.config_loader import ConfigLoader
from utils.ollama_client import (
    generate_text as local_ollama_generate_text,
    OllamaConfigurationError as LocalOllamaConfigurationError,
    OllamaRequestError as LocalOllamaRequestError,
)
from utils.ollama_cloud_client import (
    generate_text as cloud_ollama_generate_text,
    CloudOllamaConfigurationError,
    CloudOllamaRequestError,
)
from autogen_agentchat.ui import Console
from autogen_core import ClosureAgent, ClosureContext, DefaultSubscription, MessageContext, SingleThreadedAgentRuntime
from datetime import datetime
from dotenv import load_dotenv


load_dotenv()

POWERAUTOMATE_URL = os.getenv("POWERAUTOMATE_URL")

# ----------- 全域設定 -----------

DB_PATH = "resultDB.db"  # 你在 build_kb.py 裡設定的 DB 名稱
today = datetime.now().strftime("%Y-%m-%d")

# Autogen + query state
_last_autogen_result = None
global_user_query = ""

# Module-level global for status_callback
# Using global instead of threading.local/contextvars because AutoGen's FunctionTool
# executes in a different context that doesn't inherit either mechanism.
# This works because Flask processes requests sequentially within a single thread.
_current_status_callback = None


def set_status_callback_context(callback):
    """Set the status callback in global context for agent access."""
    global _current_status_callback
    _current_status_callback = callback
    print(f"✅ [Global] status_callback 已設定: {callback is not None}")


def get_status_callback_context():
    """Get the status callback from global context."""
    global _current_status_callback
    print(f"🔍 [Global] 取得 status_callback: {_current_status_callback is not None}")
    return _current_status_callback


class StepTracker:
    """
    Tracks step progress for multi-step LLM operations.

    Used to dynamically update step indices and totals when the flow
    branches into different agents (SQL, Semantic, Hybrid).
    """

    def __init__(self, initial_total: int = 4):
        self.current_index = 0
        self.estimated_total = initial_total  # Default: 4 main flow steps
        self.agent_base_index = 0  # Index when entering an agent
        self._last_step_name = None  # Track last step to avoid double-counting

    def next_step(self, step_name: str = None) -> tuple:
        """
        Advance to next step and return (current_index, estimated_total).

        Args:
            step_name: Optional step identifier to prevent double-counting.
                       If the same step_name is called twice (e.g., trying then success),
                       only the first call increments the index.

        Returns:
            tuple: (current_index, estimated_total)
        """
        # Avoid double-counting for same step (trying → success for same step)
        if step_name and step_name == self._last_step_name:
            # Same step, don't increment
            return self.current_index, self.estimated_total

        self._last_step_name = step_name
        self.current_index += 1
        return self.current_index, self.estimated_total

    def enter_agent(self, agent_name: str, agent_steps: int):
        """
        Called when entering an agent to update estimated total.

        Args:
            agent_name: Name of the agent (sql, semantic, hybrid)
            agent_steps: Estimated steps for this agent
        """
        self.agent_base_index = self.current_index
        # Extend total to include agent steps
        self.estimated_total = max(
            self.estimated_total,
            self.current_index + agent_steps
        )
        print(f"📊 [StepTracker] 進入 {agent_name} agent，預估步數更新為 {self.estimated_total}")

    def update_estimate(self, new_total: int):
        """Update estimated total if needed."""
        self.estimated_total = max(self.estimated_total, new_total)

    def reset(self):
        """Reset tracker for a new query."""
        self.current_index = 0
        self.estimated_total = 4
        self.agent_base_index = 0
        self._last_step_name = None


# Module-level global for step tracker
# Same reason as status_callback - AutoGen doesn't inherit threading.local/contextvars
_current_step_tracker = None


def get_step_tracker() -> StepTracker:
    """Get or create step tracker in global context."""
    global _current_step_tracker
    if _current_step_tracker is None:
        _current_step_tracker = StepTracker()
        print(f"✅ [Global] StepTracker 已建立")
    return _current_step_tracker


def reset_step_tracker():
    """Reset step tracker for a new query session."""
    global _current_step_tracker
    if _current_step_tracker is None:
        _current_step_tracker = StepTracker()
    _current_step_tracker.reset()
    print(f"🔄 [Global] StepTracker 已重置")


faiss_repository = FAISSRepository()
kb_model, kb_index, kb_texts = faiss_repository.load_resources()
metadata = faiss_repository.get_metadata()
faiss_id_to_text = faiss_repository.get_faiss_id_map()
sql_agent = SQLAgent()  # 初始化 SQLAgent

semantic_agent = SemanticAgent(
    kb_model=kb_model,
    kb_index=kb_index,
    kb_texts=kb_texts,
    metadata=metadata,
    faiss_id_to_text=faiss_id_to_text
)  # 初始化語意代理
hybrid_agent = HybridQueryAgent(
    semantic_agent=semantic_agent,
    sql_agent=sql_agent)


# ----------- 以下開始嘗試用AutoGen -----------

def semantic_agent_handle(message: str) -> str:
    """
    Invokes the SemanticAgent to perform semantic retrieval and synthesis based on the user's natural language question.

    This function accepts a single message as input and:
      - Encodes the question using a sentence-transformer model.
      - Searches a FAISS vector index and SQLite database for the most relevant historic case records, dynamically determining the number of matches to retrieve based on query specificity.
      - Groups and summarizes multiple retrieved records using a local LLM (with automatic model fallback and chunked/recursive summarization to handle token limits).
      - Returns a synthesized summary of key findings, typical solutions, or recurring incident patterns in plain text.

    Use this function when the user request is in natural language and requires semantic understanding, case similarity search, incident clustering, or aggregation of unstructured problem/solution experiences.

    Parameters:
        message (str): The user's question or problem statement in natural language.

    Returns:
        str: An LLM-generated summary or best-practice overview synthesized from the most relevant historic cases.

    Example:
        reply = semantic_agent_handle("What are common solutions for Teams connectivity issues in the past six months?")
        print(reply)
    """
    print(f"🟦 semantic_agent_handle called with message: {message}")
    # Get status_callback from thread-local context (Phase 6 enhancement)
    status_callback = get_status_callback_context()
    tracker = get_step_tracker()
    tracker.enter_agent("semantic", 2)  # Semantic agent has ~2 LLM steps

    # Phase 6.7: Create wrapped_callback to inject step_index/total_steps
    # Phase 6.8: Add parent_step and is_substep for hierarchical display
    def wrapped_callback(provider=None, status=None, message=None, step=None, step_label=None, **kwargs):
        if status_callback:
            idx, total = tracker.next_step(step)  # Pass step to avoid double-counting
            status_callback(
                provider=provider,
                status=status,
                message=message,
                step=step,
                step_label=step_label,
                step_index=idx,
                total_steps=total,
                parent_step="tool_select",  # Agent steps are children of "選擇工具"
                is_substep=True
            )

    result = semantic_agent.handle(message, status_callback=wrapped_callback)
    print("🟦 semantic_agent.handle return:", repr(result))
    print(
        f"🔍 SemanticAgent 處理結果：{result}{
            '...' if len(result) > 1000 else ''}")
    return result


def sql_agent_handle(message: str) -> str:
    """
    Invokes the SQLAgent to handle structured data requests based on a user's natural language query.

    This function:
      - Uses an LLM to decompose the user's question into a SQL query prompt and an analysis prompt.
      - Generates an appropriate SQL query to aggregate or summarize data from a SQLite database of case records.
      - Executes the SQL query and retrieves structured results as a pandas DataFrame.
      - Optionally summarizes large query results in multiple chunks using an LLM, then recursively merges these summaries for a concise overview.
      - Returns a combined human-readable summary and a model-generated insight covering statistics, trends, or patterns found in the data.

    Use this function for queries involving statistics, record counts, field-based filtering, database aggregation, or when the user's intent is to obtain structured, tabular, or quantitative information.

    Parameters:
        message (str): The user's question or command describing the data requirement in natural language.

    Returns:
        str: Combined summary and LLM-generated analysis of the queried data, suitable for direct presentation or reporting.

    Example:
        reply = sql_agent_handle("Show the number of incidents by subcategory for the past year")
        print(reply)
    """
    # 呼叫 SQLAgent 處理 SQL 查詢
    print(f"🟦 sql_agent_handle called with message: {message}")
    # Get status_callback from thread-local context (Phase 6 enhancement)
    status_callback = get_status_callback_context()
    tracker = get_step_tracker()
    tracker.enter_agent("sql", 7)  # SQL agent has ~7 LLM steps

    # Phase 6.7: Create wrapped_callback to inject step_index/total_steps
    # Phase 6.8: Add parent_step and is_substep for hierarchical display
    def wrapped_callback(provider=None, status=None, message=None, step=None, step_label=None, **kwargs):
        if status_callback:
            idx, total = tracker.next_step(step)  # Pass step to avoid double-counting
            status_callback(
                provider=provider,
                status=status,
                message=message,
                step=step,
                step_label=step_label,
                step_index=idx,
                total_steps=total,
                parent_step="tool_select",  # Agent steps are children of "選擇工具"
                is_substep=True
            )

    result = sql_agent.handle(message, status_callback=wrapped_callback)
    print("🟦 sql_agent.handle return:", repr(result))
    print(f"🔍 SQLAgent 處理結果：{result}{'...' if len(result) > 1000 else ''}")
    return result


def HybridQuery_agent_handle(message: str) -> str:
    """
    Invokes the HybridQueryAgent to handle complex, multi-stage queries based on a user's natural language question.

    This function:
      - Analyzes the user's question to determine if it requires a multi-step retrieval strategy (e.g., "first filter, then semantic search" or "first semantic search, then structured aggregation").
      - If needed, decomposes the query into two or more logical steps, such as:
        1. Performing a SQL-based structured filter to select a subset of records based on conditions (e.g., time, location, device).
        2. Running semantic search within the filtered subset to find the most relevant or similar cases.
        3. Or, first retrieving semantically similar cases, then using SQLAgent to aggregate, group, or summarize their metadata (e.g., group by location/equipment).
      - Combines the results into a human-readable summary, with optional model-generated insights, patterns, and structured data output.
      - Returns an integrated answer that addresses both the semantic and statistical aspects of the user's request.

    Use this function for queries involving advanced search logic, such as combining structured filtering with semantic retrieval, or when the user's intent involves chaining multiple data operations.

    Parameters:
        message (str): The user's complex question or command describing a multi-stage data requirement in natural language.

    Returns:
        str: A combined summary and LLM-generated analysis of the hybrid query results, suitable for direct presentation or reporting.

    Example:
        reply = HybridQuery_agent_handle(
            "Among all projector incidents in Room 301 over the past month, find the case most similar to 'screen flickering' and list its detailed resolution steps."
        )
        print(reply)

    """
    print(f"🟦 hybrid_agent_handle called with message: {message}")
    # Get status_callback from thread-local context (Phase 6 enhancement)
    status_callback = get_status_callback_context()
    tracker = get_step_tracker()
    tracker.enter_agent("hybrid", 6)  # Hybrid agent has ~6 LLM steps

    # Phase 6.7: Create wrapped_callback to inject step_index/total_steps
    # Phase 6.8: Add parent_step and is_substep for hierarchical display
    def wrapped_callback(provider=None, status=None, message=None, step=None, step_label=None, **kwargs):
        if status_callback:
            idx, total = tracker.next_step(step)  # Pass step to avoid double-counting
            status_callback(
                provider=provider,
                status=status,
                message=message,
                step=step,
                step_label=step_label,
                step_index=idx,
                total_steps=total,
                parent_step="tool_select",  # Agent steps are children of "選擇工具"
                is_substep=True
            )

    result = hybrid_agent.handle(message, status_callback=wrapped_callback)
    print("🟦 hybrid_agent.handle return:", repr(result))
    print(f"🔍 HybridAgent 處理結果：{result}{'...' if len(result) > 1000 else ''}")
    return result


sql_tool = FunctionTool(
    func=sql_agent_handle,
    name="SQLAgentTool",
    description="Handles requests for structured data, such as statistical summaries, filtering records by specific fields, or generating tables from the database."
)

semantic_tool = FunctionTool(
    func=semantic_agent_handle,
    name="SemanticAgentTool",
    description="Handles requests stated in natural language to retrieve similar past incidents, summarize multiple case solutions, or provide insights based on previous experience."
)

hybrid_query_tool = FunctionTool(
    func=HybridQuery_agent_handle,   # 上面class的handle
    name="HybridQueryAgentTool",
    description="Handles complex queries that require multi-stage hybrid search, including SQL+semantic or semantic+SQL tasks."
)
# 記得在 classifier_agent.tools 內加上這個 tool


# AutoGen Agent 設定
# 這裡使用 OllamaChatCompletionClient 作為模型客戶端
# 不行就用llama3.1:8b
ollama_client = OllamaChatCompletionClient(
    model="llama3.2"
)


def call_cloud_ollama(prompt: str, model: Optional[str] = None) -> str:
    """
    三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama
    """
    # 1️⃣ 第一層：AI Builder (Power Automate)
    if POWERAUTOMATE_URL:
        try:
            payload = {"template": prompt, "userInput": ""}
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
            if res.status_code == 200:
                ai_builder_reply = res.json().get("response", "").strip()
                if ai_builder_reply:
                    print(f"✅ [AI Builder] 成功回應")
                    return ai_builder_reply
        except Exception as exc:
            print(f"⚠️ [AI Builder] 呼叫失敗：{exc}")
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama
    try:
        response = cloud_ollama_generate_text(prompt=prompt, model=model)
        if response:
            print(f"✅ [雲端 Ollama] 成功回應")
            return response.strip()
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] 失敗：{exc}")
    except Exception as exc:
        print(f"❌ [雲端 Ollama] 呼叫異常：{exc}")

    # 3️⃣ 第三層：本地 Ollama
    try:
        fallback = local_ollama_generate_text(prompt=prompt, model=model)
        if fallback:
            print(f"✅ [本地 Ollama] 成功回應")
        return (fallback or "").strip()
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        print(f"⚠️ [本地 Ollama] 失敗：{exc}")
    except Exception as exc:
        print(f"❌ [本地 Ollama] 呼叫異常：{exc}")
    return ""


classifier_agent = AssistantAgent(
    name="Classifier",
    model_client=ollama_client,
    tools=[sql_tool, semantic_tool, hybrid_query_tool],
    system_message=(
        "For every user question, you will receive an 'AI Builder Tool Suggestion' indicating which tool to use, along with the user query. "
        "Please follow the AI Builder's suggestion and respond with the appropriate tool label.\n\n"
        "Respond with exactly one of the following labels (no explanations):\n"
        "'SemanticAgentTool' or 'SQLAgentTool' or 'HybridQueryAgentTool'."
    )
)

# 用 UserProxy 代表人類使用者
user_proxy = UserProxyAgent(name="user_proxy")
team = RoundRobinGroupChat([classifier_agent, user_proxy], max_turns=2)


async def autogen_dispatch(message):
    """
    Dispatch message to classifier agent and capture the result.

    The stream yields messages during agent execution. We need to:
    1. Consume the stream (display with Console)
    2. Capture the final task result
    3. Store it in global _last_autogen_result
    4. Return the result
    """
    global _last_autogen_result

    # Run the classifier agent stream
    stream = classifier_agent.run_stream(
        task=message,
    )

    # Consume the stream and capture the result
    # The Console() will display the dialogue process
    task_result = await Console(stream)

    # Extract the actual result from TaskResult
    # TaskResult has a 'messages' attribute containing the conversation
    result_text = ""
    if task_result and hasattr(task_result, 'messages'):
        # Get the last message which should contain the agent's final response
        messages = task_result.messages
        if messages:
            last_message = messages[-1]
            # Extract content from the last message
            if hasattr(last_message, 'content'):
                result_text = str(last_message.content)

    # Store the result in global variable
    _last_autogen_result = result_text

    # Return the result
    return result_text if result_text else ""


def get_last_autogen_result():
    """
    Retrieve the last result from autogen_dispatch.

    Returns:
        str: The last autogen result, or None if no result has been captured yet.
    """
    global _last_autogen_result
    return _last_autogen_result


# ----------- AutoGen Agent 設定結束 -----------

# -----------------------------------------------------------------------------------------------------------
# ----------- 儲存查詢上下文 -----------

def save_query_context(chat_id, query, result_type,
                       filter_info=None, result_summary=None):
    filepath = f"chat_history/{chat_id}.json"
    print(f"📁 嘗試讀取對話記錄檔：{filepath}")

    try:
        with open(filepath, encoding="utf-8") as f:
            chat_data = json.load(f)

        if not isinstance(chat_data, dict) or "history" not in chat_data or not isinstance(
                chat_data["history"], list):
            print("⚠️ chat 記錄格式錯誤，重新初始化")
            chat_data = {
                "id": chat_id,
                "title": chat_id,
                "edit_title": "",
                "model": "unknown",
                "timestamp": datetime.now().isoformat(),
                "history": []
            }
        else:
            print(f"📖 成功讀取歷史記錄，現有筆數：{len(chat_data['history'])}")
    except Exception as e:
        print(f"⚠️ 無法讀取歷史，初始化為空：{e}")
        chat_data = {
            "id": chat_id,
            "title": chat_id,
            "edit_title": "",
            "model": "unknown",
            "timestamp": datetime.now().isoformat(),
            "history": []
        }

    context = {
        "type": result_type,
        "query": query,
        "filters": filter_info,
        "summary": result_summary
    }
    print(f"🧠 準備儲存的 context：{context}")

    if not chat_data["history"]:
        print("📌 尚無對話歷史，自動新增一則佔位訊息並附加 context。")
        chat_data["history"].append({
            "role": "user",
            "content": query,
            "context": context
        })
    else:
        print("🔁 已有歷史，將 context 寫入最後一則對話...")
        chat_data["history"][-1]["context"] = context

    print("📦 即將儲存的完整歷史內容預覽（最後 1 筆）：")
    print(json.dumps(chat_data["history"][-1], ensure_ascii=False, indent=2))

    try:
        os.makedirs("chat_history", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(chat_data, f, ensure_ascii=False, indent=2)
        print(f"✅ 已成功寫入檔案：{filepath}")
    except Exception as e:
        print(f"❌ 儲存記憶失敗：{e}")

# -----------------------------------------------------------------------------------------------------------

# 重構問題助手


def rewrite_query_with_aibuilder(user_query, model=None):

    prompt = f"""
        You are a query rewriting expert. Your job is to rewrite the user's natural language question into a format that is suitable for both AI-powered structured queries (such as SQL) and semantic retrieval (RAG, Retrieval-Augmented Generation).

        You are working with the following SQLite table named 'metadata':

        Columns:
        - id (text): Internal record ID, e.g., REC-20250101-0001
        - text (text): Full case description, includes issue and solution
        - subcategory (text): Issue type, e.g., 'Login', 'Teams'
        - component (text): Module or system component, e.g., 'AV_Conferencing'
        - affected_entity (text): Affected user role or feature, e.g., 'AV_MTR'
        - location (text): Site or region, e.g., 'TAIPEI-CLS'
        - opened (text): ISO timestamp (YYYY-MM-DDTHH:MM:SS), e.g., '2025-04-28T09:51:00'

        [Rewriting Rules]
        1. Only rewrite the question to make it clearer, more structured, and formal; do NOT fill in or assume any information not present in the original question.
        2. Do not change the original intent, conditions, or content of the question. Do not introduce any new assumptions.
        3. Retain all information regarding time, location, objects, or other specifics that are present in the original query.
        4. Ensure the sentence is precise and easy to understand for both structured queries and semantic retrieval tasks.
        5. Output only the rewritten query. Do not add any explanations or extra text.
        6. Do not invent or refer to columns not present in the schema.
        7. Do not generate SQL code or any code. Only output a rewritten natural language query.

        [Examples]
        Original: 最近一個發生頻率最高問題的前五名
        Rewrite: Please list the top five incident types with the highest frequency in the past month.

        Original: I want to know the occurrence frequency in a specific room.
        Rewrite: Please provide the occurrence frequency of various incident types in [Room Name] over the past month.

        Original: What are the common issues at SITE A over the past six months?
        Rewrite: Please summarize the three most frequent incident types and their counts for SITE A in the past six months.

        ---
        Original: {user_query}
        Rewrite:
        """
    # 1️⃣ 第一層：AI Builder (Power Automate)
    if POWERAUTOMATE_URL:
        try:
            payload = {"template": prompt, "userInput": user_query}
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
            if res.status_code == 200:
                rewritten = res.json().get("response", "").strip()
                if rewritten:
                    print(f"✅ [AI Builder] 改寫問題：{rewritten}")
                    return rewritten
        except Exception as e:
            print(f"⚠️ [AI Builder] 改寫問題失敗：{e}")
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama
    try:
        cloud_reply = cloud_ollama_generate_text(prompt=prompt, model=model)
        if cloud_reply:
            print(f"✅ [雲端 Ollama] 改寫問題：{cloud_reply}")
            return cloud_reply.strip()
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] 改寫失敗：{exc}")
    except Exception as exc:
        print(f"❌ [雲端 Ollama] 改寫異常：{exc}")

    # 3️⃣ 第三層：本地 Ollama
    try:
        local_reply = local_ollama_generate_text(prompt=prompt, model=model)
        if local_reply:
            print(f"✅ [本地 Ollama] 改寫問題：{local_reply}")
            return local_reply.strip()
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        print(f"⚠️ [本地 Ollama] 改寫失敗：{exc}")
    except Exception as exc:
        print(f"❌ [本地 Ollama] 改寫異常：{exc}")

    print("❌ [Query Rewrite] 所有模型均失敗，回傳原問題")
    return user_query


def get_tool_suggestion_with_reason_sentence(
        rewritten_query, model=None):
    prompt = f"""
    Given the rewritten user question below and the available tools, reply ONLY with the name of the most suitable tool to use for answering this question.
    - Do NOT provide any explanation, reason, or formatting.
    - The tool name MUST match exactly as listed: SQLAgentTool or SemanticAgentTool or HybridQueryAgentTool.

    Available tools:
    1. SQLAgentTool: Only use if the question is a SINGLE, clearly-structured or statistical query, such as record counts, field-based filtering, time-based trends, or simple aggregated summaries.

    2. SemanticAgentTool: Only use if the question is a SINGLE, straightforward natural language request for similar cases, solutions, or insights (such as "show examples", "find similar issues", "how was X resolved?").

    3. HybridQueryAgentTool: If the question involves MULTIPLE steps, complex logic, or a combination of structured/statistical and semantic/meaning-based analysis, ALWAYS choose HybridQueryAgentTool. If you are unsure or there are any signs of multiple intents, dependencies, or the need to chain tools, prefer HybridQueryAgentTool.

    If the question is NOT an extremely direct, one-step SQL count/filter, DO NOT choose SQLAgentTool.
    If the query involves more than one action, more than one intent, filtering followed by analysis, or ANY multi-step reasoning—even if implied—ALWAYS choose HybridQueryAgentTool.
    If there is ANY ambiguity or you are unsure, ALWAYS choose HybridQueryAgentTool.

    User question: {rewritten_query}

    Your reply (tool name only):
    """

    # 1️⃣ 第一層：AI Builder (Power Automate)
    if POWERAUTOMATE_URL:
        try:
            payload = {"template": prompt, "userInput": rewritten_query}
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                if reply:
                    print(f"✅ [AI Builder] Tool Suggestion: {reply}")
                    return reply
        except Exception as e:
            print(f"⚠️ [AI Builder] Tool Suggestion 失敗：{e}")
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama
    try:
        cloud_reply = cloud_ollama_generate_text(prompt=prompt, model=model)
        if cloud_reply:
            print(f"✅ [雲端 Ollama] Tool Suggestion: {cloud_reply}")
            return cloud_reply.strip()
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] Tool Suggestion 失敗：{exc}")
    except Exception as exc:
        print(f"❌ [雲端 Ollama] Tool Suggestion 異常：{exc}")

    # 3️⃣ 第三層：本地 Ollama
    try:
        local_reply = local_ollama_generate_text(prompt=prompt, model=model)
        if local_reply:
            print(f"✅ [本地 Ollama] Tool Suggestion: {local_reply}")
            return local_reply.strip()
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        print(f"⚠️ [本地 Ollama] Tool Suggestion 失敗：{exc}")
    except Exception as exc:
        print(f"❌ [本地 Ollama] Tool Suggestion 異常：{exc}")

    print("❌ [Tool Suggestion] 所有模型均失敗")
    return ""


def is_rag_query_via_powerautomate(message, model=None):
    """
    三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama
    判斷是否為需要查詢知識庫的 RAG 問題
    """
    prompt = (
        "You are a classifier for a helpdesk system. Decide if the user's question requires retrieving data from a local knowledge base (RAG) or is just a general assistant query.\n"
        "- If the question needs to look up incidents, case history, or internal knowledge, reply ONLY with: 1\n"
        "- If it is general, chit-chat, or unrelated to the knowledge base, reply ONLY with: 2\n"
        "- Do NOT add explanation or extra text.\n\n"
        "User Question: " + message
    )

    # 1️⃣ 第一層：AI Builder (Power Automate)
    if POWERAUTOMATE_URL:
        try:
            payload = {"template": prompt, "userInput": ""}
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                if reply:
                    print(f"✅ [AI Builder] RAG 判斷: {reply}")
                    return reply.strip() != "2"
        except Exception as e:
            print(f"⚠️ [AI Builder] RAG 判斷失敗：{e}")
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama
    try:
        cloud_reply = cloud_ollama_generate_text(prompt=prompt, model=model)
        if cloud_reply:
            print(f"✅ [雲端 Ollama] RAG 判斷: {cloud_reply}")
            return cloud_reply.strip() != "2"
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] RAG 判斷失敗：{exc}")
    except Exception as exc:
        print(f"❌ [雲端 Ollama] RAG 判斷異常：{exc}")

    # 3️⃣ 第三層：本地 Ollama
    try:
        local_reply = local_ollama_generate_text(prompt=prompt, model=model)
        if local_reply:
            print(f"✅ [本地 Ollama] RAG 判斷: {local_reply}")
            return local_reply.strip() != "2"
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        print(f"⚠️ [本地 Ollama] RAG 判斷失敗：{exc}")
    except Exception as exc:
        print(f"❌ [本地 Ollama] RAG 判斷異常：{exc}")

    print("⚠️ [RAG 判斷] 所有模型均失敗，預設判定為 RAG 問題")
    return True  # 預設為 RAG 問題，避免遺漏重要查詢


def ai_builder_check_has_result(
        kb_context, rewritten_message=None, model=None):
    """
    三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama
    判斷知識庫查詢結果是否包含有效資料
    """
    prompt = (
        "You are an objective evaluator. Your task is to check if the following system reply successfully retrieved any relevant data for the user's query.\n"
        "Rules:\n"
        "- If the reply contains relevant data or specific content, reply with only: 1\n"
        "- If the reply clearly shows no data found (such as only saying 'no data', 'not found', or similar), reply with only: 2\n"
        "- Do NOT provide any explanation or any words other than '1' or '2'.\n\n"
        "User query:\n"
        f"{rewritten_message}\n\n"
        "System reply:\n"
        f"{kb_context}"
    )

    # 1️⃣ 第一層：AI Builder (Power Automate)
    if POWERAUTOMATE_URL:
        try:
            payload = {"template": prompt, "userInput": ""}
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=360)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                if reply:
                    print(f"✅ [AI Builder] 查詢內容判斷: {reply}")
                    return reply == "1"
        except Exception as e:
            print(f"⚠️ [AI Builder] 查詢內容判斷失敗：{e}")
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama
    try:
        cloud_reply = cloud_ollama_generate_text(prompt=prompt, model=model)
        if cloud_reply:
            print(f"✅ [雲端 Ollama] 查詢內容判斷: {cloud_reply}")
            return cloud_reply.strip() == "1"
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] 查詢內容判斷失敗：{exc}")
    except Exception as exc:
        print(f"❌ [雲端 Ollama] 查詢內容判斷異常：{exc}")

    # 3️⃣ 第三層：本地 Ollama
    try:
        local_reply = local_ollama_generate_text(prompt=prompt, model=model)
        if local_reply:
            print(f"✅ [本地 Ollama] 查詢內容判斷: {local_reply}")
            return local_reply.strip() == "1"
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        print(f"⚠️ [本地 Ollama] 查詢內容判斷失敗：{exc}")
    except Exception as exc:
        print(f"❌ [本地 Ollama] 查詢內容判斷異常：{exc}")

    print("⚠️ [查詢內容判斷] 所有模型均失敗，預設判定為有資料")
    return True  # 預設為有資料，避免誤判


def get_llm_reply_with_fallback(
        template, user_input_section, model=None):
    """
    三層 fallback: AI Builder → 雲端 Ollama → 本地 Ollama
    生成最終用戶可讀的回答
    """
    # 1️⃣ 第一層：AI Builder (Power Automate)
    if POWERAUTOMATE_URL:
        try:
            print("📡 傳送 prompt 至 AI Builder...")
            payload = {"template": template, "userInput": user_input_section}
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=360)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                if reply:
                    print("✅ [AI Builder] 回應成功（前 1000 字）：")
                    print(reply[:1000] + ("..." if len(reply) > 1000 else ""))
                    return reply
        except Exception as e:
            print(f"⚠️ [AI Builder] 呼叫失敗：{e}")
    else:
        print("⚠️ [AI Builder] 未設定 URL，跳過")

    # 2️⃣ 第二層：雲端 Ollama
    ollama_input = template + user_input_section
    try:
        cloud_reply = cloud_ollama_generate_text(prompt=ollama_input, model=model)
        if cloud_reply:
            print("✅ [雲端 Ollama] 回應成功（前 1000 字）：")
            print(cloud_reply[:1000] + ("..." if len(cloud_reply) > 1000 else ""))
            return cloud_reply.strip()
    except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
        print(f"⚠️ [雲端 Ollama] 失敗：{exc}")
    except Exception as exc:
        print(f"❌ [雲端 Ollama] 異常：{exc}")

    # 3️⃣ 第三層：本地 Ollama
    try:
        local_reply = local_ollama_generate_text(prompt=ollama_input, model=model)
        if local_reply:
            print("✅ [本地 Ollama] 回應成功（前 1000 字）：")
            print(local_reply[:1000] + ("..." if len(local_reply) > 1000 else ""))
            return local_reply.strip()
    except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
        print(f"⚠️ [本地 Ollama] 失敗：{exc}")
    except Exception as exc:
        print(f"❌ [本地 Ollama] 異常：{exc}")

    print("❌ 所有 LLM 模型均失敗")
    return "⚠️ 所有 AI 模型目前無法提供回應，請稍後再試。"


async def run_offline_gpt(message, model=None,
                          history=[], chat_id=None):
    print("🟢---------------------------------------------------------------------------------------------------------------------- 開始啟動 GPT 回答流程---------------------------------------------------------------------------------------------------------------------- ")
    print(f"📝 使用者輸入：{message}")
    print(f"🧠 chat_id: {chat_id}")

# -----------------------------------------------------------------------------------------
    print("🟢---------------------------------------------------------------------------------------------------------------------- 開始判斷是否適合 RAG 問題-------------------------------------------------------------------------------------------------------------------- ")

    # 🟧 [RAG問題判斷] 一定要在所有處理前面 ok
    if not is_rag_query_via_powerautomate(message):
        print("🟧 [流程] 判斷為【非RAG問題】，直接交給通用GPT回答")
        general_prompt = (
            "You are a helpful assistant. Answer the user's question directly. "
            "Do not reference or rely on any internal knowledge base."
        )
        cloud_prompt = f"{general_prompt}\n\nUser Question:\n{message}"
        reply = call_cloud_ollama(cloud_prompt, model)
        if reply:
            print("🟧 [非RAG回覆] 雲端 Ollama 回應：", reply)
            save_query_context(
                chat_id,
                message,
                "General",
                result_summary=reply)
            return reply
        print("⚠️ [非RAG問題] 雲端 Ollama 回應為空或失敗，改試 Power Automate")

        if not POWERAUTOMATE_URL:
            print("⚠️ [非RAG問題] 未設定 Power Automate URL，回傳預設錯誤訊息")
            return "⚠️ 雲端模型目前無法提供回應，請稍後再試。"

        try:
            payload = {
                "template": general_prompt,
                "userInput": message
            }
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                print("🟧 [非RAG回覆] AI Builder 回應：", reply)
                if reply:
                    save_query_context(
                        chat_id, message, "General", result_summary=reply)
                    return reply
                print("⚠️ 非RAG問題 AI Builder 回應為空，回傳預設錯誤訊息")
                return "⚠️ 雲端模型目前無法提供回應，請稍後再試。"
            print(f"❌ 非RAG問題 回應錯誤，狀態碼：{res.status_code}")
        except Exception as e:
            print(f"❌ 非RAG問題 呼叫AI Builder失敗或逾時：{e}")
        return "⚠️ 雲端模型目前無法提供回應，請稍後再試。"
# -----------------------------------------------------------------------------------------

# -----------------------------------------------------------------------------------------
    print("🟢---------------------------------------------------------------------------------------------------------------------- 開始替你改進問句-------------------------------------------------------------------------------------------------------------------- ")
    message = f"Today is {today}.\n{message}"
    # 🟦 [新增] 送進 autogen 前，先給 AI Builder 改寫
    rewritten_message = rewrite_query_with_aibuilder(message)
    global global_user_query
    global_user_query = rewritten_message
    print(f"📝 改寫後的問題：{rewritten_message}")

    print("🟢---------------------------------------------------------------------------------------------------------------------- 開始替你選擇工具-------------------------------------------------------------------------------------------------------------------- ")
    tool_name = get_tool_suggestion_with_reason_sentence(rewritten_message)
    print(f"🟦 AI Builder Suggests: {tool_name}")

    # 你可以選擇要不要直接拿這個 tool_name 作為 classifier agent 輸入的提示（如加在 prompt 前面）
    autogen_input_message = f"[AI Builder Tool Suggestion]: {tool_name}\nUser Query: {rewritten_message}"
    # 🟢 進入 retry loop
    max_retry = 2  # 只重試一次
    retry_count = 0
    while retry_count < max_retry:
        try:

            # 然後送給 autogen_dispatch(autogen_input_message)
            kb_context = await autogen_dispatch(autogen_input_message)
            # 如果 autogen_dispatch 成功，直接往下
            break
        except Exception as e:
            if "event loop is closed" in str(e).lower():
                retry_count += 1
                continue  # 再跑一次 loop
            else:
                print(f"❌ autogen_dispatch 發生其他錯誤：{e}")
                kb_context = ""
                break  # 其他錯誤不 retry
    # 確保 kb_context 永遠是字串
    if not isinstance(kb_context, str):
        kb_context = str(kb_context) if kb_context is not None else ""
    # 增加 robust 檢查
    if not kb_context or not isinstance(
            kb_context, str) or kb_context.strip().lower() in ["", "none", "null"]:
        print("🟢---------------------------------------------------------------------------------------------------------------------- 工具呼叫失敗或無資料，改用 hybrid_agent fallback-------------------------------------------------------------------------------------------------------------------- ")
        print("⚠️ autogen_dispatch 工具呼叫失敗或無資料，改用 hybrid_agent fallback")
        kb_context = hybrid_agent.handle(message)
        print("🔄 [HybridAgent 回覆]：", kb_context)

    if kb_context.startswith("[SQL Agent 回覆]"):
        first_tool = "SQLAgent"
    elif kb_context.startswith("[Semantic Agent 回覆]"):
        first_tool = "SemanticAgent"
    else:
        first_tool = "Unknown"

    # 整理對話歷史
    context = ""
    if not isinstance(history, list):
        print("⚠️ 對話歷史格式錯誤，初始化為空 list")
        history = []
    for turn in history[-2:]:
        role = "User" if turn["role"] == "user" else "Assistant"
        context += f"{role}: {turn['content']}\n"

    # 建立 PowerAutomate 專用 Prompt（分開 template + userInput）
    template = (
        "You are a knowledgeable helpdesk assistant. "
        "You will first review some relevant case entries, then answer the user's question based on context and your reasoning.\n\n"
        "Please format your response as bullet points. Each bullet should be clear, concise, and focus on a single idea. "
        "Avoid long paragraphs or excessive explanations. Do NOT include Markdown or code blocks.\n\n"
        "==== [Retrieved Knowledge Base Entries] ====\n"
    )

    user_input_section = (
        f"{kb_context.strip()}\n\n"

        "==== [User's Current Question] ====\n"
        f"User: {message}\n"
        "==== [Your Response] ====\n"
        "Assistant:"
    )

    print("🧠 知識庫摘要處理完成")
    print(f"📚 知識庫摘要\n：{kb_context}")
    reply = get_llm_reply_with_fallback(template, user_input_section)
    # 2. 判斷是否要 fallback

    if not ai_builder_check_has_result(reply, rewritten_message):
        print("🟢---------------------------------------------------------------------------------------------------------------------- 判斷回覆是否有結果-------------------------------------------------------------------------------------------------------------------- ")
        if first_tool == "Unknown":
            print("🟨 [未識別 agent]，直接回傳目前結果，不進行 fallback。")
            # 可直接 return 或繼續往下執行流程
            pass  # 或 return kb_context
        elif first_tool == "SQLAgent":
            print("🔄 [SQLAgent 回覆為無結果]，改用 hybrid_agent fallback")
            kb_context = hybrid_agent.handle(message)
            print("🔄 [SemanticAgent 回覆]：", kb_context)

            user_input_section = (
                f"{kb_context.strip()}\n\n"
                "==== [User's Current Question] ====\n"
                f"User: {message}\n"
                "==== [Your Response] ====\n"
                "Assistant:"
            )
            reply = get_llm_reply_with_fallback(template, user_input_section)

        elif first_tool == "SemanticAgent":
            print("🔄 [SemanticAgent 回覆為無結果]，改用 hybrid_agent fallback")
            kb_context = hybrid_agent.handle(message)
            print("🔄 [SQLAgent 回覆]：", kb_context)
            user_input_section = (
                f"{kb_context.strip()}\n\n"

                "==== [User's Current Question] ====\n"
                f"User: {message}\n"
                "==== [Your Response] ====\n"
                "Assistant:"
            )
            reply = get_llm_reply_with_fallback(template, user_input_section)
        else:
            kb_context = hybrid_agent.handle(message)
            print("🔄 [SQLAgent 回覆]：", kb_context)
            user_input_section = (
                f"{kb_context.strip()}\n\n"

                "==== [User's Current Question] ====\n"
                f"User: {message}\n"
                "==== [Your Response] ====\n"
                "Assistant:"
            )
            print("⚠️ [查詢內容判斷] AI Builder 判斷為無資料，將進行 fallback")
            reply = get_llm_reply_with_fallback(template, user_input_section)
            # ...你的 fallback 流程...

    save_query_context(
        chat_id,
        message,
        "RAG-Integrated",
        result_summary=reply)
    print("🟢---------------------------------------------------------------------------------------------------------------------- GPT結束回答流程-------------------------------------------------------------------------------------------------------------------- ")
    return reply if reply else "⚠️ 沒有收到模型回應。"


# ==================== Enhanced Version with Status Tracking ====================

def _call_llm_with_status(
    prompt: str,
    preferred_provider: str = 'auto',
    preferred_model: str = None,
    status_callback=None,
    step: str = None,
    step_label: str = None,
    step_index: int = None,
    total_steps: int = None
) -> dict:
    """
    Internal helper: Call LLM with provider preference and status tracking

    Args:
        prompt: The prompt to send to LLM
        preferred_provider: 'auto' | 'ai_builder' | 'cloud_ollama' | 'local_ollama'
        preferred_model: Model identifier
        status_callback: Callback function for status updates
        step: Step identifier (e.g., 'classification', 'rewrite')
        step_label: Human-readable step label (e.g., '判斷問題類型')
        step_index: Current step number (1-based)
        total_steps: Estimated total steps

    Returns:
        {
            "response": "LLM response text",
            "active_provider": "provider_name",
            "active_model": "model_name"
        }
    """
    def emit_status(provider: str, status: str, message: str):
        if status_callback:
            status_callback(
                provider=provider,
                status=status,
                message=message,
                step=step,
                step_label=step_label,
                step_index=step_index,
                total_steps=total_steps
            )

    # Determine provider order based on preference
    if preferred_provider == 'auto':
        provider_order = ['ai_builder', 'cloud_ollama', 'local_ollama']
    elif preferred_provider in ['ai_builder', 'cloud_ollama', 'local_ollama']:
        # Preferred provider first, then fallback to others
        all_providers = ['ai_builder', 'cloud_ollama', 'local_ollama']
        provider_order = [preferred_provider] + [p for p in all_providers if p != preferred_provider]
    else:
        provider_order = ['ai_builder', 'cloud_ollama', 'local_ollama']

    active_provider = None
    active_model = preferred_model or 'default'

    for provider in provider_order:
        try:
            if provider == 'ai_builder':
                if not POWERAUTOMATE_URL:
                    emit_status('ai_builder', 'failed', 'AI Builder 未設定 URL，跳過')
                    continue

                emit_status('ai_builder', 'trying', '正在連線 AI Builder...')
                try:
                    payload = {"template": prompt, "userInput": ""}
                    res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
                    if res.status_code == 200:
                        reply = res.json().get("response", "").strip()
                        if reply:
                            emit_status('ai_builder', 'success', 'AI Builder 連線成功')
                            return {
                                "response": reply,
                                "active_provider": "ai_builder",
                                "active_model": "ai_builder_default"
                            }
                    emit_status('ai_builder', 'failed', 'AI Builder 回應為空')
                except Exception as e:
                    emit_status('ai_builder', 'failed', f'AI Builder 連線失敗: {str(e)[:50]}')

            elif provider == 'cloud_ollama':
                emit_status('cloud_ollama', 'trying', '正在連線 Cloud Ollama...')
                try:
                    model_to_use = preferred_model if preferred_model and preferred_model != 'auto' else None
                    response = cloud_ollama_generate_text(prompt=prompt, model=model_to_use)
                    if response:
                        emit_status('cloud_ollama', 'success', 'Cloud Ollama 連線成功')
                        config = ConfigLoader().get_cloud_ollama_config()
                        actual_model = model_to_use or config.get('default_model', 'unknown')
                        return {
                            "response": response.strip(),
                            "active_provider": "cloud_ollama",
                            "active_model": actual_model
                        }
                    emit_status('cloud_ollama', 'failed', 'Cloud Ollama 回應為空')
                except (CloudOllamaConfigurationError, CloudOllamaRequestError) as e:
                    emit_status('cloud_ollama', 'failed', f'Cloud Ollama 失敗: {str(e)[:50]}')
                except Exception as e:
                    emit_status('cloud_ollama', 'failed', f'Cloud Ollama 異常: {str(e)[:50]}')

            elif provider == 'local_ollama':
                emit_status('local_ollama', 'trying', '正在連線 Local Ollama...')
                try:
                    model_to_use = preferred_model if preferred_model and preferred_model != 'auto' else None
                    response = local_ollama_generate_text(prompt=prompt, model=model_to_use)
                    if response:
                        emit_status('local_ollama', 'success', 'Local Ollama 連線成功')
                        config = ConfigLoader().get_local_ollama_config()
                        actual_model = model_to_use or config.get('default_model', 'unknown')
                        return {
                            "response": response.strip(),
                            "active_provider": "local_ollama",
                            "active_model": actual_model
                        }
                    emit_status('local_ollama', 'failed', 'Local Ollama 回應為空')
                except (LocalOllamaConfigurationError, LocalOllamaRequestError) as e:
                    emit_status('local_ollama', 'failed', f'Local Ollama 失敗: {str(e)[:50]}')
                except Exception as e:
                    emit_status('local_ollama', 'failed', f'Local Ollama 異常: {str(e)[:50]}')

        except Exception as e:
            emit_status(provider, 'failed', f'{provider} 異常: {str(e)[:50]}')

    # All providers failed - emit step_failed status
    emit_status(
        provider=None,
        status='step_failed',
        message='所有 AI 服務在此步驟均失敗'
    )

    return {
        "response": "⚠️ 所有 AI 模型目前無法提供回應，請稍後再試。",
        "active_provider": None,
        "active_model": None,
        "error_step": step  # Include which step failed
    }


async def run_offline_gpt_with_status(
    message: str,
    preferred_provider: str = 'auto',
    preferred_model: str = None,
    history: list = None,
    chat_id: str = None,
    status_callback=None
) -> dict:
    """
    Enhanced version of run_offline_gpt with real-time status tracking

    Args:
        message: User query message
        preferred_provider: 'auto' | 'ai_builder' | 'cloud_ollama' | 'local_ollama'
        preferred_model: Preferred model identifier
        history: Chat history list
        chat_id: Chat session ID
        status_callback: Callback function(provider, status, message) for real-time updates

    Returns:
        {
            "answer": "AI response text",
            "active_provider": "cloud_ollama",
            "active_model": "gpt-oss:120b"
        }
    """
    if history is None:
        history = []

    # Reset step tracker for new query session
    reset_step_tracker()

    print("🟢 [With Status] 開始啟動 GPT 回答流程")
    print(f"📝 使用者輸入：{message}")
    print(f"🎯 偏好 Provider: {preferred_provider}, Model: {preferred_model}")

    def emit_status(provider: str, status: str, msg: str):
        if status_callback:
            status_callback(provider, status, msg)

    active_provider = None
    active_model = preferred_model or 'unknown'

    # 🟧 [RAG問題判斷]
    # Use simplified check - call LLM to determine if RAG query
    rag_check_prompt = f"""
    Determine if the following question requires searching a knowledge base of IT incident cases.
    Answer only "YES" if it asks about incidents, solutions, cases, or IT issues.
    Answer only "NO" if it's a general question like greetings, weather, or non-IT topics.

    Question: {message}
    Answer (YES/NO only):
    """

    check_result = _call_llm_with_status(
        rag_check_prompt,
        preferred_provider,
        preferred_model,
        status_callback,
        step="classification",
        step_label="判斷問題類型",
        step_index=1,
        total_steps=4
    )

    is_rag = "YES" in check_result.get("response", "").upper()
    active_provider = check_result.get("active_provider")
    active_model = check_result.get("active_model")

    if not is_rag:
        print("🟧 [流程] 判斷為【非RAG問題】，直接交給通用GPT回答")
        general_prompt = (
            "You are a helpful assistant. Answer the user's question directly. "
            "Do not reference or rely on any internal knowledge base.\n\n"
            f"User Question:\n{message}"
        )

        result = _call_llm_with_status(
            general_prompt,
            preferred_provider,
            preferred_model,
            status_callback,
            step="final_answer",
            step_label="產生回答",
            step_index=2,
            total_steps=2  # Non-RAG branch: only classification + final_answer
        )

        save_query_context(chat_id, message, "General", result_summary=result.get("response", ""))

        return {
            "answer": result.get("response", "⚠️ 沒有收到模型回應。"),
            "active_provider": result.get("active_provider"),
            "active_model": result.get("active_model"),
            "error_step": result.get("error_step")  # Propagate error_step if all providers failed
        }

    # RAG query flow
    print("🟢 [With Status] 開始 RAG 查詢流程")

    # Rewrite query
    message_with_date = f"Today is {today}.\n{message}"
    rewrite_prompt = f"""
    Rewrite the following user question to be clearer and more structured for database search.
    Only output the rewritten question, no explanations.

    Original: {message_with_date}
    Rewritten:
    """

    rewrite_result = _call_llm_with_status(
        rewrite_prompt,
        preferred_provider,
        preferred_model,
        status_callback,
        step="rewrite",
        step_label="改寫問題",
        step_index=2,
        total_steps=4
    )
    rewritten_message = rewrite_result.get("response", message_with_date).strip()
    if not rewritten_message or len(rewritten_message) < 5:
        rewritten_message = message_with_date

    print(f"📝 改寫後的問題：{rewritten_message}")

    global global_user_query
    global_user_query = rewritten_message

    # Get tool suggestion
    tool_prompt = f"""
    Given the user question, reply ONLY with one of: SQLAgentTool, SemanticAgentTool, HybridQueryAgentTool

    - SQLAgentTool: For statistical queries, counts, filtering
    - SemanticAgentTool: For finding similar cases, solutions
    - HybridQueryAgentTool: For complex multi-step queries

    Question: {rewritten_message}
    Tool (one word only):
    """

    tool_result = _call_llm_with_status(
        tool_prompt,
        preferred_provider,
        preferred_model,
        status_callback,
        step="tool_select",
        step_label="選擇工具",
        step_index=3,
        total_steps=4
    )
    tool_name = tool_result.get("response", "HybridQueryAgentTool").strip()
    print(f"🛠️ 工具建議: {tool_name}")

    # Dispatch to agent
    autogen_input_message = f"[AI Builder Tool Suggestion]: {tool_name}\nUser Query: {rewritten_message}"

    # Set status_callback in thread-local context for agent access (Phase 6)
    set_status_callback_context(status_callback)

    try:
        kb_context = await autogen_dispatch(autogen_input_message)
    except Exception as e:
        print(f"⚠️ autogen_dispatch 失敗: {e}")
        kb_context = ""
    finally:
        # Clear the context after dispatch
        set_status_callback_context(None)

    if not kb_context or not isinstance(kb_context, str) or kb_context.strip().lower() in ["", "none", "null"]:
        print("⚠️ 工具呼叫失敗，改用 hybrid_agent fallback")
        kb_context = hybrid_agent.handle(message, status_callback=status_callback)

    # Generate final response
    template = (
        "You are a knowledgeable helpdesk assistant. "
        "Review the relevant case entries and answer the user's question.\n\n"
        "Format your response as clear bullet points.\n\n"
        "==== [Retrieved Knowledge Base Entries] ====\n"
    )

    user_input_section = (
        f"{kb_context.strip()}\n\n"
        "==== [User's Current Question] ====\n"
        f"User: {message}\n"
        "==== [Your Response] ====\n"
        "Assistant:"
    )

    final_prompt = template + user_input_section

    final_result = _call_llm_with_status(
        final_prompt,
        preferred_provider,
        preferred_model,
        status_callback,
        step="final_answer",
        step_label="產生回答",
        step_index=4,
        total_steps=4
    )

    reply = final_result.get("response", "⚠️ 沒有收到模型回應。")
    active_provider = final_result.get("active_provider")
    active_model = final_result.get("active_model")
    error_step = final_result.get("error_step")  # Track which step failed (if any)

    # Save context
    save_query_context(chat_id, message, "RAG-Integrated", result_summary=reply)

    print("🟢 [With Status] GPT 回答流程結束")

    return {
        "answer": reply,
        "active_provider": active_provider,
        "active_model": active_model,
        "error_step": error_step  # Propagate error_step if all providers failed
    }
