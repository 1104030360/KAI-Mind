import os
import pickle
import faiss
import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sentence_transformers import CrossEncoder
import pandas as pd
import matplotlib.pyplot as plt
import re
import io
import base64
import sqlite3
import requests
import hashlib
from dotenv import load_dotenv
from sklearn.metrics.pairwise import cosine_similarity
from repositories import FAISSRepository
from core.config_loader import ConfigLoader
from gpt_utils import generate_with_ollama_fallback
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


# 載入環境變數
load_dotenv()
POWERAUTOMATE_URL = os.getenv("POWERAUTOMATE_URL")  # 🔁 請換成你的實際網址

# Phase 12 Emergent Fix: AI timeout reduced from 360s to 60s
# Long timeouts block Flask workers, causing system-wide unavailability
AI_TIMEOUT = 60




DB_PATH = "resultDB.db"  # 你在 build_kb.py 裡設定的 DB 名稱

def id_to_int64(uid):
    return int(hashlib.sha256(uid.encode("utf-8")).hexdigest(), 16) % (1 << 63)


class SemanticAgent:
    def __init__(self, model=None, kb_model=None, kb_index=None, kb_texts=None, metadata=None, faiss_id_to_text=None):
        default_model = ConfigLoader().get_ollama_config().get("default_model", "deepseek-coder-v2:latest")
        self.model = model or default_model
        repo = None
        if kb_model is None or kb_index is None or kb_texts is None:
            repo = FAISSRepository()
            kb_model, kb_index, kb_texts = repo.load_resources()
        if metadata is None:
            repo = repo or FAISSRepository()
            metadata = repo.get_metadata()
        if faiss_id_to_text is None:
            repo = repo or FAISSRepository()
            faiss_id_to_text = repo.get_faiss_id_map()

        self.faiss_repo = repo
        self.kb_model = kb_model
        self.kb_index = kb_index
        self.kb_texts = kb_texts
        self.metadata = metadata or []  # 避免 metadata=None 時出錯
        self.cross_encoder = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')  # 你也可以換更大的模型
        self.faiss_id_to_text = faiss_id_to_text or {}  # 避免 faiss_id_to_text=None 時出錯
        self.faiss_to_real_id = {
            id_to_int64(item["id"]): item["id"] for item in self.metadata
        }

    def _call_ollama_generate(self, prompt, model_override=None):
        # 不傳 model 參數，讓 generate_with_ollama_fallback()
        # 自動使用雲端 (gpt-oss:120b) 和本地 (llama3.2:latest) 的默認模型
        reply = generate_with_ollama_fallback(prompt)
        if not reply:
            print("⚠️ [SemanticAgent] Ollama 回傳空白內容")
        return reply
        
    # 壓縮多段摘要
    # 將多段摘要合併成一段
    def _recursive_merge(self, summaries, token_limit, prompt_reserve):
        available_tokens = token_limit - prompt_reserve

        def estimate_token(text):
            return int(len(text) / 4)

        merged_groups = []
        group = []
        token_count = 0
        for s in summaries:
            t = estimate_token(s)
            if token_count + t > available_tokens and group:
                merged_groups.append(group)
                group = [s]
                token_count = t
            else:
                group.append(s)
                token_count += t
        if group:
            merged_groups.append(group)

        results = []

        for i, group in enumerate(merged_groups, 1):
            print(f"📡 嘗試使用 AI Builder 分析第 {i} 組合併摘要...")
            group_text = "\n\n".join([f"({j+1}) {s.strip()}" for j, s in enumerate(group)])

            payload = {
                "template": (
                    "You are a professional analyst. Your task is to carefully synthesize a single, integrated summary from the multiple summaries below.\n\n"
                    "Instructions:\n"
                    "- Read all summaries thoroughly.\n"
                    "- Integrate and organize all key facts, solutions, unique details, and noteworthy insights from every summary into a single, coherent paragraph.\n"
                    "- Do NOT omit any important or unique information, even if it appears only in one summary.\n"
                    "- Do NOT invent, reinterpret, or speculate beyond what is present in the input summaries.\n"
                    "- Do NOT add explanations, bullet points, headings, or any additional text outside the summary paragraph.\n"
                    "- Avoid simple concatenation; logically combine and de-duplicate overlapping information where appropriate.\n\n"
                    "Summaries:\n"
                ),
                "userInput": (
                    group_text +
                    "\n\nWrite ONE comprehensive and well-organized summary paragraph that integrates ALL essential and unique points from the summaries above. Do not add any explanation or extra text."
                )
            }

            try:
                res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=AI_TIMEOUT)
                if res.status_code == 200:
                    reply = res.json().get("response", "").strip()
                    print(f"✅ AI Builder 回應合併摘要：{reply}")
                else:
                    print(f"⚠️ AI Builder 回傳狀態碼異常：{res.status_code}")
                    reply = None
            except Exception as e:
                print(f"❌ AI Builder 呼叫失敗或逾時：{e}")
                reply = None

            if not reply:
                merge_prompt = "Based on the following summaries, please synthesize the main insights:\n\n"
                for j, s in enumerate(group, 1):
                    merge_prompt += f"（第 {j} 段摘要）{s}\n\n"
                merge_prompt += "Please provide an overall concluding observation:"
                reply = self._run_with_fallback(merge_prompt)
                print(f"🔁 fallback 模型合併結果：{reply}")

            results.append(reply if reply else "❌ 合併失敗")

        return results[0] if len(results) == 1 else self._recursive_merge(results, token_limit, prompt_reserve)
    
    # 使用 ollama 執行模型
    def _run_with_fallback(self, prompt):
        """
        二層 fallback: 雲端 Ollama → 本地 Ollama
        (注意：此函数只在 AI Builder 失败后被调用，所以不包含 AI Builder)
        """
        # 2️⃣ 第二層：雲端 Ollama
        try:
            reply = cloud_ollama_generate_text(prompt, model=self.model)
            if reply:
                print(f"✅ [雲端 Ollama] 回應成功")
                return reply
        except (CloudOllamaConfigurationError, CloudOllamaRequestError) as exc:
            print(f"⚠️ [雲端 Ollama] 呼叫失敗：{exc}")

        # 3️⃣ 第三層：本地 Ollama
        try:
            reply = local_ollama_generate_text(prompt, model=self.model)
            if reply:
                print(f"✅ [本地 Ollama] 回應成功")
                return reply
        except (LocalOllamaConfigurationError, LocalOllamaRequestError) as exc:
            print(f"⚠️ [本地 Ollama] 呼叫失敗：{exc}")

        print("❌ 所有 Ollama fallback 失敗")
        return None
    
    
    def _filter_irrelevant(self, group, user_query):
        entries_text = "\n".join([f"{j+1}. {txt.strip()}" for j, txt in enumerate(group)])
        prompt = (
            f"User question: {user_query}\n\n"
            "Below is a list of knowledge entries that were semantically retrieved. "
            "Your job is to strictly filter out any entry that is not directly relevant to the user question above.\n\n"
            "Instructions:\n"
            "- Review each entry carefully.\n"
            "- Only keep entries that clearly and directly address or answer the user question.\n"
            "- Remove any entry that is unrelated, only loosely related, or irrelevant.\n"
            "- Do NOT rewrite, summarize, or explain any entries.\n"
            "- Do NOT add comments, numbers, or any extra text.\n"
            "- Only output the original full text of each relevant entry, exactly as it appears, separated by newlines.\n"
            "- If none of the entries are relevant, output NOTHING (empty response).\n\n"
            "Entries:\n"
            f"{entries_text}\n\n"
            "Return format:\n"
            "[Relevant Entries Only, one per line]"
        )
        payload = {"template": prompt, "userInput": ""}
        try:
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=AI_TIMEOUT)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                filtered = [line.strip() for line in reply.split("\n") if line.strip()]
                return filtered
        except Exception as e:
            print(f"❌ 過濾呼叫失敗：{e}")
        return group  # fallback: 沒過濾就全保留


    def _summarize_retrieved_kb(self, retrieved, user_query):
        if not retrieved:
            print("⚠️ 無資料可摘要（retrieved 為空）")
            return ""

        print("🧠 正在進行分段摘要處理（retrieved KB）...")
        print(f"📦 輸入筆數：{len(retrieved)}")

        model_token_limits = {
            "orca2:13b": 8192,
            "nous-hermes2:10.7b": 8192,
            "mistral": 8192,
            "phi4-mini": 4096,
            "phi3:mini": 4096,
            "command-r7b:latest": 4096,
            "openchat:7b": 4096,
            "deepseek-coder-v2:latest": 16384,
            "deepseek-coder:latest": 16384,
        }
        token_limit = model_token_limits.get(self.model, 4096)
        prompt_reserve = 500
        available_tokens = token_limit - prompt_reserve
        print(f"🔍 模型 {self.model} 的 token 限制：{token_limit}")
        print(f"🧠 可用 token 數量：{available_tokens}（扣除提示詞保留 {prompt_reserve}）")

        def estimate_token(text):
            return int(len(text) / 4)

        groups = []
        group = []
        token_sum = 0
        print("🔍 正在分組知識庫資料...")
        for text in retrieved:
            tokens = estimate_token(text)
            print(f"📦 處理文本：{text}... (估計 token: {tokens})")
            if token_sum + tokens > available_tokens and group:
                groups.append(group)
                group = [text]
                token_sum = tokens
            else:
                group.append(text)
                token_sum += tokens
        if group:
            groups.append(group)

        print(f"📦 共分成 {len(groups)} 組，每組平均 {token_sum / len(groups):.2f} tokens")
        chunk_summaries = []
        
        for i, group in enumerate(groups, 1):
            
            print(f"📡 嘗試使用 AI Builder 分析第 {i} 組摘要...")
            
            # step 1: 用 AI Builder 過濾，留下只跟 user 問題相關的 entry
            filtered_group = self._filter_irrelevant(group, user_query)  # 你要讓 _summarize_retrieved_kb() 支援傳入 user_query
            if not filtered_group:
                print(f"⚠️ Group {i} 全部被過濾，略過本組")
                continue
            
            entries_text = "\n".join([f"{j+1}. {txt.strip()}" for j, txt in enumerate(filtered_group)])
            payload = {
                "template": (
                    "You are a professional analyst. Your job is to synthesize a concise, comprehensive summary from a set of knowledge entries related to an IT incident or user question.\n\n"
                    "Instructions:\n"
                    "- Carefully read all entries below.\n"
                    "- Summarize the key facts, patterns, and handling methods found in the entries.\n"
                    "- Do NOT omit any important fact, unique approach, or noteworthy outcome from any entry.\n"
                    "- Do NOT invent or reinterpret information that does not appear in the entries.\n"
                    "- Avoid simply merging sentences; instead, integrate all unique points logically.\n"
                    "- Output a single, well-organized summary paragraph that covers all key and unique points.\n"
                    "- Do NOT add explanations about your process or any extra text before/after the summary.\n\n"
                    "Knowledge entries:\n"
                ),
                "userInput": (
                    entries_text +
                    "\n\nWrite one comprehensive summary paragraph that includes all essential and unique points from the entries above."
                )
            }
            print(f"📡 傳送 prompt 至 Power Automate...{payload}")

            try:
                res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=AI_TIMEOUT)
                if res.status_code == 200:
                    reply = res.json().get("response", "").strip()
                    print(f"✅ AI Builder 回應摘要：{reply}")
                else:
                    print(f"⚠️ AI Builder 回傳狀態碼異常：{res.status_code}")
                    reply = None
            except Exception as e:
                print(f"❌ AI Builder 呼叫失敗或逾時：{e}")
                reply = None

            if not reply:
                prompt = (
                    "Summarize the following entries. Do NOT omit any important fact or unique detail. "
                    "Do NOT invent or reinterpret information.\n\n" +
                    entries_text +
                    "\n\nWrite one concise but complete summary paragraph. Ensure all key and unique points are included."
                )

                reply = self._run_with_fallback(prompt)
                print(f"🔁 fallback 模型摘要結果：{reply}")

            chunk_summaries.append(reply if reply else "❌ 本段摘要失敗")
            
        if not chunk_summaries or all(not s.strip() for s in chunk_summaries):
            print("⚠️ 沒有可用摘要內容，直接 return 空字串")
            return ""

        if len(chunk_summaries) == 1:
            return chunk_summaries[0]
        else:
            return self._recursive_merge(chunk_summaries, token_limit, prompt_reserve)



    def _determine_top_k(self, user_input, fallback=30, min_top_k=30, max_top_k=50):
        print("🧠 [SemanticAgent] 使用 AI Builder 預測合適的 top_k 數量（HTTP 模式）...")
        
        # ✅ Power Automate 用：Prompt 與 user_input 分開
        powerautomate_prompt_template = (
            "You are a knowledge retrieval assistant. Based on the user's question, decide how many similar cases (top_k) should be retrieved from the knowledge base.\n\n"
            "Guidelines:\n"
            "- If the question is **very specific** (mentions error codes, clear symptoms, or keywords), return a **small** top_k = 30.\n"
            "- If the question is **vague or general** (like 'why is it slow?' or 'something went wrong'), return a **larger** top_k = 40.\n"
            "- If the user asks for a **summary, report, or trend**, use a **larger** top_k = 50.\n"
            "\n**Output Rule:**\n"
            "- Reply ONLY with a single integer: 30, 40, or 50 (no text, no symbols, no units, no punctuation).\n"
            "- Do NOT add explanation, description, or any extra words.\n"
            "- Any output that is not exactly one of 30, 40, or 50 will be considered an error.\n\n"
            "User question: "
        )

        
        # ✅ 原本的 prompt（保留合併版本）— 用於本地模型
        prompt = (
            powerautomate_prompt_template + f"{user_input}\n\nAnswer:"
        )

        # ✅ 先嘗試透過 Power Automate 的 AI Builder 分析
        try:
            payload = {
                "template": powerautomate_prompt_template,
                "userInput": user_input,
            }
            print(f"📡 傳送 prompt 至 Power Automate...")
            res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=AI_TIMEOUT)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                print(f"📥 AI Builder 回應：{reply}")
                match = re.search(r"\b(30|40|50)\b", reply)   # <<< 只抓 30,40,50
                if match:
                    top_k = int(match.group(1))
                    return max(min_top_k, min(top_k, max_top_k))
                else:
                    print("⚠️ 回應中未偵測到合法數字 top_k")
            else:
                print(f"❌ AI Builder 回應錯誤，狀態碼：{res.status_code}")
        except Exception as e:
            print(f"❌ AI Builder 呼叫失敗或逾時，使用 fallback 模型：{e}")

        # ✅ 使用三層 fallback（AI Builder → 雲端 Ollama → 本地 Ollama）
        print("🧠 嘗試使用 Ollama fallback...")
        reply = self._call_ollama_generate(prompt)
        if reply:
            print(f"📥 模型回覆：{reply}")
            match = re.search(r"\b(30|40|50)\b", reply)
            if match:
                top_k = int(match.group(1))
                return max(min_top_k, min(top_k, max_top_k))

        print(f"⚠️ 所有方式皆失敗，使用預設 fallback 值 {fallback}")
        return fallback

    def _search_knowledge_base(self, query, kb_subset=None, top_k=None):
        print("🔍 [SemanticAgent] 執行語意查詢...")

        # 情境1：有多步 filter 傳進來的 DataFrame 子集（FilterMetadata）
        if kb_subset is not None:
            df = kb_subset.reset_index(drop=True)
            candidate_texts = df["text"].tolist()
            n = len(candidate_texts)
            print(f"📋 [語意查詢] 當前子集筆數：{n}")

            # 1. bi-encoder 先過濾，前 50（不滿 50 就全部）
            bi_top_k = min(50, n)
            query_vec = self.kb_model.encode([query])
            candidate_vecs = self.kb_model.encode(candidate_texts)
            similarities = cosine_similarity(query_vec, candidate_vecs)[0]
            bi_top_indices = similarities.argsort()[::-1][:bi_top_k]
            print(f"🔍 bi-encoder 前 {bi_top_k} indices：", bi_top_indices)
            print(f"🔍 bi-encoder 分數：", similarities[bi_top_indices])

            # 2. cross-encoder rerank 這 bi_top_k 筆
            cross_pairs = [(query, candidate_texts[i]) for i in bi_top_indices]
            cross_scores = self.cross_encoder.predict(cross_pairs)
            sorted_cross = cross_scores.argsort()[::-1]

            # 3. 依 top_k 取 cross-encoder 最前 k
            if top_k is None:
                top_k = self._determine_top_k(query)
                print(f"🤖 動態決定 top_k = {top_k}")
            final_top_k = min(top_k, bi_top_k)
            selected_cross_indices = sorted_cross[:final_top_k]
            selected_indices = bi_top_indices[selected_cross_indices]  # 這樣才能正確對應 DataFrame row

            # Debug print
            print("\n===== [子集 Cross-Encoder rerank] =====")
            for rank, idx in enumerate(selected_indices):
                print(f"  Top#{rank+1:2d}: Index={idx:3d} | Bi分數={similarities[idx]:.4f} | Cross分數={cross_scores[selected_cross_indices[rank]]:.4f} | 內容：{candidate_texts[idx][:40]}...")
            print("===================================\n")

            # 4. 整理 DataFrame，無論幾筆都加 bi/cross 分數
            result_df = df.iloc[selected_indices].copy()
            print(f"📦 共找到 {len(result_df)} 筆相關知識庫資料")
            print(result_df.head(10))  # debug
            return result_df

        else:
            
            if self.kb_model is None or self.kb_index is None or self.kb_texts is None:
                print("❌ 知識庫尚未載入")
                return []
            
                    # 【步驟 1】先用 FAISS bi-encoder 快速抓 top N (建議 N=100)
            faiss_top_k = min(100, len(self.kb_texts))
            query_vec = self.kb_model.encode([query])
            D, I = self.kb_index.search(np.array(query_vec), faiss_top_k)
            print(f"💡 Bi-encoder 先抓出 top {faiss_top_k} 筆")
            
            candidate_texts = [self.faiss_id_to_text.get(i, "") for i in I[0]]
            
            # 【步驟 2】用 cross-encoder 對 top N 做 rerank
            cross_pairs = [(query, text) for text in candidate_texts]
            print("🧠 Cross-encoder rerank 中... (如果100筆，通常1秒內)")
            cross_scores = self.cross_encoder.predict(cross_pairs)  # array
            sorted_indices = cross_scores.argsort()[::-1]
            
            # 【步驟 3】動態決定最後 top_k（取 rerank 分數最高的前 top_k）
            if top_k is None:
                top_k = self._determine_top_k(query)
                print(f"🤖 動態決定 top_k = {top_k}")
                
            selected_indices = sorted_indices[:top_k]
            print(f"前面動態查詢決定是要取 top_k={top_k} 筆")
            print(f"🏆 Cross-encoder rerank 取前 {top_k} 筆")
            # ====== [RERANK DEBUG PRINT] ======
            print("\n===== [Bi-encoder 距離、Cross-encoder 分數] =====")
            for i, idx in enumerate(sorted_indices[:10]):   # 只印前 10
                print(f"  Rank#{i+1:2d}  Index={idx:3d}  Cross分數={cross_scores[idx]:.4f}  Bi距離={D[0][idx]:.4f} | 內容：{candidate_texts[idx][:50]}...")
            print("被選中的 top_k index：", selected_indices)
            print("===================================\n")
            # ====== END ======
            
            # 【步驟 4】依 cross-encoder 排序後的 FAISS id 補查 SQLite
            results = []
            try:
                conn = sqlite3.connect(DB_PATH)
                cur = conn.cursor()
                print("📂 開啟 SQLite 資料庫連線")
                for idx in selected_indices:
                    faiss_id = I[0][idx]
                    real_id = self.faiss_to_real_id.get(faiss_id, "❌ 無法對應")
                    text = self.faiss_id_to_text.get(faiss_id, "❌ 找不到句子")
                    print(f"📌 FAISS ID: {faiss_id} → 原始 ID: {real_id}")

                    cur.execute("SELECT * FROM metadata WHERE id = ?", (real_id,))
                    row = cur.fetchone()
                    if row:
                        columns = [desc[0] for desc in cur.description]
                        row_dict = dict(zip(columns, row))
                        print(f"🧾 成功查回資料庫資料：{row_dict}")
                    else:
                        row_dict = None
                        print("⚠️ 查不到 SQLite 資料（可能是 ID 不存在）")

                    results.append({
                        "text": text,
                        "real_id": real_id,
                        "row": row_dict
                    })
            except Exception as e:
                print(f"❌ 連線 SQLite 失敗：{e}")
            finally:
                try:
                    conn.close()
                    print("✅ 關閉 SQLite 連線")
                except Exception as e:
                    print(f"⚠️ 關閉連線時出錯：{e}")

            print(f"📦 共找到 {len(results)} 筆 Cross-Encoder rerank 過的資料")
            return results
            

    def _emit_step(self, status_callback, step, step_label, provider, status, message, step_index=None, total_steps=None):
        """Emit status event if callback is provided."""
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

    def handle(self, query, top_k=None, status_callback=None):
        print(f"📥 [SemanticAgent] 接收到查詢：{query}")

        # Step 1: 搜尋知識庫 (includes _determine_top_k LLM call)
        self._emit_step(status_callback, "semantic.search", "搜尋知識庫", "ollama", "trying", "正在搜尋相關案例...")
        retrieved_pairs = self._search_knowledge_base(query, top_k)
        self._emit_step(status_callback, "semantic.search", "搜尋知識庫", "ollama", "success", f"找到 {len(retrieved_pairs)} 筆相關案例")

        # 加入 Entry 分隔與欄位格式化
        retrieved_texts = []
        for idx, entry in enumerate(retrieved_pairs, 1):
            row = entry.get("row")
            if row:
                description = (
                    f"--- Incident Entry {idx} ---\n"
                    f"ID: {row.get('id', '')}\n"
                    f"Text: {row.get('text', '')}\n"
                    f"Subcategory: {row.get('subcategory', '')}\n"
                    f"Component: {row.get('component', '')}\n"
                    f"AffectedEntity: {row.get('affected_entity', '')}\n"
                    f"Location: {row.get('location', '')}\n"
                    f"Opened: {row.get('opened', '')}\n"
                    f"AnalysisTime: {row.get('analysisTime', '')}"
                )
            else:
                description = f"--- Entry {idx} ---\n{entry.get('text', '❌ 無原始文字')}"

            retrieved_texts.append(description)

        # Step 2: 做摘要 (LLM call)
        self._emit_step(status_callback, "semantic.summarize", "摘要結果", "ai_builder", "trying", "正在摘要搜尋結果...")
        summary = self._summarize_retrieved_kb(retrieved_texts, user_query=query)
        self._emit_step(status_callback, "semantic.summarize", "摘要結果", "ollama", "success", "摘要完成")

        print("📝 [SemanticAgent] 知識庫摘要完成：")
        print(summary)

        # 額外列印 ID
        print("📋 查詢對應 ID 在 sqlite db 中：")
        for idx, entry in enumerate(retrieved_pairs, 1):
            print(f"🆔 Entry {idx} → ID: {entry['real_id']}")

        return "[Semantic Agent 回覆]\n" + summary
