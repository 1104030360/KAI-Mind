
import os
import requests
import json
import re
import sqlite3
import pandas as pd
from agents.semantic_agent import SemanticAgent
from agents.sql_agent import SQLAgent
from dotenv import load_dotenv
from core.config_loader import ConfigLoader
from gpt_utils import generate_with_ollama_fallback

load_dotenv()
POWERAUTOMATE_URL = os.getenv("POWERAUTOMATE_URL")


class HybridQueryAgent:
    def __init__(self, semantic_agent: SemanticAgent, sql_agent: SQLAgent, model=None, db_path="resultDB.db"):
        default_model = ConfigLoader().get_ollama_config().get("default_model", "deepseek-coder-v2:latest")
        self.model = model or default_model
        self.db_path = db_path
        self.semantic_agent = semantic_agent
        self.sql_agent = sql_agent
        print(f"🔧 [HybridQueryAgent] 初始化，使用模型：{self.model}\n\n資料庫路徑：{self.db_path}")

    def _call_ollama_generate(self, prompt, model_override=None):
        # 不傳 model 參數，讓 generate_with_ollama_fallback()
        # 自動使用雲端 (gpt-oss:120b) 和本地 (llama3.2:latest) 的默認模型
        reply = generate_with_ollama_fallback(prompt)
        if not reply:
            print("⚠️ [HybridQueryAgent] Ollama 回傳空白內容")
        return reply
    @staticmethod    
    def extract_json_array(text):
        # 嘗試正則抽取最外層的 JSON array
        match = re.search(r'(\[[\s\S]*\])', text)
        if match:
            return match.group(1)
        return text  # fallback
        
    def plan_pipeline(self, user_query):
        """
        用 LLM/AI Builder 將 user_query 拆解為多步 pipeline。
        若 AI Builder 失敗，fallback 雲端/本地 Ollama（三層 fallback）。
        """
        prompt = f"""
        You are working with an incident/event database (pandas DataFrame: FilterMetadata or SQL table: metadata) with the following columns (schema for reference only):

        - id (int): Internal case ID, e.g., 40125246
        - text (str): Full case description, includes issue and solution
        - subcategory (str): Issue type, e.g., 'Login', 'Teams'
        - component (str): Module or system component, e.g., 'AV_Conferencing', 'AV_Audio'
        - affected_entity (str): Affected user role or feature, e.g., 'AV_MTR'
        - location (str): Site or region, e.g., 'TAIPEI-CLS'
        - opened (datetime): Case created datetime, e.g., '2025-04-28 09:51:00'

        IMPORTANT:
        - 'AV', 'AV_Audio', 'AV_Video', etc. ONLY appear in component, NOT in subcategory.
        - 'subcategory' contains types like 'Login', 'Teams', 'Functionality', 'Crash/Hang/Freeze'.
        - If user query mentions 'AV', filter component.

        ================== TASK ==================

        Given the user query below, plan a step-by-step pipeline to answer it.

        Available tools:

        1: SQLAgentTool
        - Use ONLY for requests that require explicit structured or statistical data retrieval, such as counting records, filtering by exact field values (e.g., location, time, category), generating tables, time-based trends, or aggregated summaries.
        - Do NOT use for queries that involve fuzzy matching, semantic similarity, general descriptions, or ambiguous/natural language search.
        - Typical use cases: "How many Teams issues occurred in the past month?", "List the top 3 problem types in Room 301", "Show incident counts by location."
        - If you are unsure, prefer SemanticAgentTool.

        2: SemanticAgentTool
        - Use for all other requests, including those requiring semantic understanding, fuzzy search, natural language matching, finding similar/related incidents, or retrieving previous resolutions by meaning.
        - Typical use cases: "Find similar cases to this description", "What were the solutions for login failures?", "Show incident details most similar to this problem."

        For each step:
        - If the step can be directly and *precisely* answered by structured field-based queries (such as count, filter, group by field), use SQLAgentTool.
        - For all other intents—including those involving natural language, semantic meaning, or similarity—use SemanticAgentTool.

        Return your answer as a JSON array of objects, where each object has:
        - "tool": (integer, 1 or 2)
        - "prompt": (string, clear natural language instruction for the step)

        Example:
        [
        {{"tool": 1, "prompt": "Count the number of Teams incidents in Room 301 during the past month."}},
        {{"tool": 2, "prompt": "Find cases most similar to 'screen flickering' in those incidents and summarize the solutions."}}
        ]

        Do not provide any explanations or extra formatting.
        Output ONLY the JSON array of objects as your answer. Do not add any text, comments, or explanations before or after the JSON. Do not use Markdown formatting. Your output MUST be a valid JSON array in a single line.

        User query: {user_query}

        Pipeline steps (JSON array of tool+prompt objects):
        """


        

        # 1. 嘗試 PowerAutomate
        try:
            res = requests.post(POWERAUTOMATE_URL, json={"template": prompt, "userInput": ""}, timeout=60)
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                reply = self.extract_json_array(reply)
                print("🟦 [Pipeline Planner] AI Builder 回覆：\n\n", reply)
                steps = json.loads(reply)
                return steps
            else:
                print(f"⚠️ [Pipeline Planner] AI Builder 回應失敗，狀態碼：\n\n{res.status_code}")
        except Exception as e:
            print(f"⚠️ [Pipeline Planner] AI Builder 失敗：\n\n{e}")

        # 2. fallback: 雲端 Ollama（自動三層 fallback）
        reply = self._call_ollama_generate(prompt)
        if reply:
            print("🟦 [Pipeline Planner] 雲端 Ollama 回應：\n\n", reply)
            try:
                reply = self.extract_json_array(reply)
                steps = json.loads(reply)
            except Exception as json_e:
                print(f"⚠️ [Pipeline Planner] 無法解析雲端回應：\n\n{json_e}")
                steps = [{"tool": 1, "prompt": user_query}]
            return steps

        print("❌ [Pipeline Planner] 雲端模型無回應，改回預設單步 SQL")
        return [{"tool": 1, "prompt": user_query}]

    def summarize_pipeline_result(self, query):
        if isinstance(query, str):
            return query
        elif isinstance(query, list):
            return "\n".join(query)
        try:
            import pandas as pd
            if isinstance(query, pd.DataFrame):
                return query.to_string(index=False)
            return json.dumps(query, ensure_ascii=False, indent=2)
        except:
            return str(query)
        
        
        
    def summarize_with_ai_builder(self, text):
        prompt = (
            "You are an expert IT/business analyst.\n"
            "Your task is to summarize the following case/query result for a business or IT report.\n"
            "Focus on extracting key findings, trends, major incidents, frequent issues, and actionable recommendations.\n"
            "• Do NOT list every row or copy the original table.\n"
            "• Group similar events or issues, and only mention individual records if truly exceptional or notable.\n"
            "• Prefer concise bullet points. If a single summary paragraph is clearer, use that format.\n"
            "• Do NOT add any explanations, headings, markdown, or text before/after the summary.\n"
            "• Your answer should contain only the summary, nothing else.\n\n"
            f"Result:\n{text}\n\nSummary:"
        )
        # 先嘗試 PowerAutomate
        try:
            print("----------------------------------------------------------------------------------------------------------------------🚀 [AI Builder Summary] 發送 prompt 給 AI Builder----------------------------------------------------------------------------------------------------------------------")
            res = requests.post(
                POWERAUTOMATE_URL,
                json={"template": prompt, "userInput": ""},
                timeout=60
            )
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                print("🟩 [AI Builder Summary] 回覆：\n\n", reply)
                return reply
            else:
                print(f"⚠️ [AI Builder Summary] 回應失敗，狀態碼：\n\n{res.status_code}")
        except Exception as e:
            print(f"⚠️ [AI Builder Summary] 失敗：\n\n{e}")

        # fallback: 雲端 Ollama（自動三層 fallback）
        reply = self._call_ollama_generate(prompt)
        if reply:
            print("🟩 [Ollama Summary] 回覆\n\n", reply)
            return reply
        print("❌ [Ollama Summary] 無法取得回應，改回原文")

        # fallback: 若真的不行就原樣回傳
        return text
    # 拆解查詢步驟
    def decompose_query_to_steps(self, user_query):
        prompt = f"""
            You are a helpdesk assistant.
            Given a complex user query, break it down into an ordered list of minimal, independent sub-questions that can be solved step by step.
            Each sub-question should be a standalone instruction for one pipeline step, clear and concise, without overlapping context.
            **Do not include any generic or system-level steps such as connecting to the database.**
            **Each sub-question should take as its input the output from the previous step, so that the plan forms a step-by-step pipeline to answer the overall query.**

            Return your answer as a JSON array of strings, one per step, like:
            [
            "Step 1: ...",
            "Step 2: ...",
            "Step 3: ..."
            ]
            Do not add any explanations or extra formatting.
            **If you are unsure, always omit general or initialization steps and focus only on the actual query/filtering/analysis operations.**


            User query: {user_query}

            Stepwise plan (JSON array of strings):
        """
        try:
            print("----------------------------------------------------------------------------------------------------------------------🚀 [Decompose Step] 發送 prompt 給 AI Builder----------------------------------------------------------------------------------------------------------------------")
            res = requests.post(
                POWERAUTOMATE_URL,
                json={"template": prompt, "userInput": ""},
                timeout=60
            )
            if res.status_code == 200:
                reply = res.json().get("response", "").strip()
                print("🟦 [Decompose Step] 回覆：", reply)
                steps = json.loads(reply)
                return steps
            else:
                print(f"⚠️ [Decompose Step] AI Builder 回應失敗，狀態碼：\n\n{res.status_code}")
        except Exception as e:
            print(f"⚠️ [Decompose Step] AI Builder 失敗：\n\n{e}")
        # fallback: 單步
        return [user_query]
    
    def load_full_dataframe(self):
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql_query("SELECT * FROM metadata", conn)
        conn.close()
        return df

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

    def handle(self, user_query, filters=None, semantic_k=3, status_callback=None):
        print("🟦 HybridQueryAgent.handle called:\n\n", user_query)

        # Step 1: 拆解查詢步驟 (LLM call)
        self._emit_step(status_callback, "hybrid.decompose", "拆解查詢", "ollama", "trying", "正在拆解複雜查詢...")
        subquestions = self.decompose_query_to_steps(user_query) # 拆解查詢步驟ok
        self._emit_step(status_callback, "hybrid.decompose", "拆解查詢", "ollama", "success", f"拆解為 {len(subquestions)} 個步驟")
        print("🟧 拆解步驟:\n\n", subquestions)
        FilterMetadata = self.load_full_dataframe()  # 初始化，第一次給全庫 DataFrame
        # Pipeline 最前面
        if 'opened' in FilterMetadata.columns and FilterMetadata['opened'].dtype == 'O':  # 'O' 就是 object/string
            # 支援 ISO8601 / 混合格式，失敗則標記為 NaT 並過濾掉，避免解析例外
            FilterMetadata['opened'] = pd.to_datetime(
                FilterMetadata['opened'],
                format='ISO8601',
                errors='coerce'
            )
            FilterMetadata = FilterMetadata.dropna(subset=['opened'])
        last_success_df = None   # 保留最近有查到資料的 DataFrame
        result_summary = ""      # 最後要回傳的結果 summary

        for step_idx, subq in enumerate(subquestions):
            print(f"🔸 Pipeline step {step_idx+1}: \n\n{subq}")
            # Step 2: 規劃 Pipeline (LLM call)
            self._emit_step(status_callback, "hybrid.plan", f"規劃步驟 {step_idx+1}", "ollama", "trying", f"正在規劃第 {step_idx+1} 步...")
            steps = self.plan_pipeline(subq)
            self._emit_step(status_callback, "hybrid.plan", f"規劃步驟 {step_idx+1}", "ollama", "success", f"規劃完成: {len(steps)} 個工具")
            print(f"   規劃 tools: \n\n{steps}")
            step_success = False   # 用來記錄這一小步有沒有查到資料
            for tool_idx, step in enumerate(steps):
                tool = step["tool"]
                prompt = step["prompt"]
                print(f"   Tool step {tool_idx+1}: {tool} ({prompt})")
                success = False
                try:
                    if tool == 1:
                        # SQLAgentTool
                        print("🟦 Using SQLAgentTool")
                        user_question_dataframe_prompt, user_question_analysis_prompt = self.sql_agent._split_user_question(prompt, mode="hybrid")
                        if not user_question_dataframe_prompt or not user_question_analysis_prompt:
                            msg = "[SQL Agent 回覆]\n⚠️ 無法從 LLM 拆解使用者問題，請檢查模型設定或輸入格式。"
                            continue
                        sql_prompt = self.sql_agent._build_prompt(user_question_dataframe_prompt, mode="hybrid")
                        raw_sql = self.sql_agent._generate_pandas_filter(sql_prompt, FilterMetadata)
                        if not raw_sql:
                            msg = "[SQL Agent 回覆]\n⚠️ 無法從 LLM 生成有效 SQL 查詢語句。"
                            continue
                        dataframe_code = self.sql_agent._extract_pandas_filter_code(raw_sql)
                        if not dataframe_code:
                            msg = "[SQL Agent 回覆]\n⚠️ 無法從回應中擷取 SQL 指令。"
                            continue
                        df = self.sql_agent._run_pandas_filter(FilterMetadata, dataframe_code)
                        if df is not None and not df.empty:
                            last_success_df = df.copy()
                            FilterMetadata = df
                            print(f"🔍 FilterMetadata 目前筆數：{len(FilterMetadata)}")
                            success = True
                        else:
                            print("----------------------------------------------------------------------------------------------------------------------[SQLAgentTool] 查無資料，自動 fallback SemanticAgentTool----------------------------------------------------------------------------------------------------------------------")
                            # fallback: semantic
                            result_df = self.semantic_agent._search_knowledge_base(prompt, kb_subset=FilterMetadata)
                            if result_df is not None and not result_df.empty:
                                last_success_df = result_df.copy()
                                FilterMetadata = result_df
                                print(f"🔍 FilterMetadata 目前筆數（semantic fallback）：{len(FilterMetadata)}")
                                success = True
                            else:
                                continue

                    elif tool == 2:
                        # SemanticAgentTool
                        result_df = self.semantic_agent._search_knowledge_base(prompt, kb_subset=FilterMetadata)
                        if result_df is not None and not result_df.empty:
                            last_success_df = result_df.copy()
                            FilterMetadata = result_df
                            print(f"🔍 FilterMetadata 目前筆數（semantic）：{len(FilterMetadata)}")
                            success = True
                        else:
                            print("----------------------------------------------------------------------------------------------------------------------[SemanticAgentTool] 查無資料，自動 fallback SQLAgentTool----------------------------------------------------------------------------------------------------------------------")
                            user_question_dataframe_prompt, user_question_analysis_prompt = self.sql_agent._split_user_question(prompt, mode="hybrid")
                            if not user_question_dataframe_prompt or not user_question_analysis_prompt:
                                continue
                            sql_prompt = self.sql_agent._build_prompt(user_question_dataframe_prompt, mode="hybrid")
                            raw_sql = self.sql_agent._generate_pandas_filter(sql_prompt, FilterMetadata)
                            dataframe_code = self.sql_agent._extract_pandas_filter_code(raw_sql)
                            df = self.sql_agent._run_pandas_filter(FilterMetadata, dataframe_code)
                            if df is not None and not df.empty:
                                last_success_df = df.copy()
                                FilterMetadata = df
                                print(f"🔍 FilterMetadata 目前筆數（SQL fallback）：{len(FilterMetadata)}")
                                success = True
                            else:
                                continue

                    else:
                        msg = f"❌ Pipeline stopped: unknown tool {tool}."
                        continue

                except Exception as e:
                    msg = f"⚠️ Pipeline 執行失敗：\n\n{e}"
                    print(msg)
                    continue



        max_rows = 50
        if last_success_df is not None and not last_success_df.empty:
            if len(last_success_df) > max_rows:
                csv_str = last_success_df.head(max_rows).to_csv(index=False)
                note = f"（僅顯示前 {max_rows} 筆，完整結果請去線上excel表看）"
            else:
                csv_str = last_success_df.to_csv(index=False)
                note = ""
            result_summary = f"✅ 查詢完成，找到 {len(last_success_df)} 筆資料 {note}，資料如下：\n{csv_str}"
        else:
            result_summary = "⚠️ 所有步驟都查無資料，請嘗試不同的查詢條件。"
            
        # Step 3: 決定摘要類型 (LLM call)
        self._emit_step(status_callback, "hybrid.summary_type", "判斷摘要類型", "ai_builder", "trying", "正在判斷最佳摘要方式...")
        summary_type = self.sql_agent.ask_ai_builder_summary_type(user_query)
        self._emit_step(status_callback, "hybrid.summary_type", "判斷摘要類型", "ai_builder", "success", f"選擇類型: {summary_type}")
        print(f"🟦 AI Builder 建議 summary 類型：{summary_type}")

        if summary_type == "1":
            result = result_summary
        else:
            # Step 4: 產生摘要 (LLM call)
            self._emit_step(status_callback, "hybrid.summarize", "產生摘要", "ai_builder", "trying", "正在產生智慧摘要...")
            result = self.summarize_with_ai_builder(result_summary)
            self._emit_step(status_callback, "hybrid.summarize", "產生摘要", "ai_builder", "success", "摘要完成")

        return result
