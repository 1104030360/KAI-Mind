# sql_agent.py
from utils.ollama_client import OllamaRequestError
from utils.ollama_client import OllamaConfigurationError
import re
import sqlite3
import pandas as pd
from pandas.io.sql import DatabaseError
import requests  # 放在最上面也可以
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta

from core.config_loader import ConfigLoader
from gpt_utils import generate_with_ollama_fallback, chat_with_ollama_fallback

today = datetime.now().strftime("%Y-%m-%d")
one_month_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

load_dotenv()
POWERAUTOMATE_URL = os.getenv("POWERAUTOMATE_URL")  # 🔁 請換成你的實際網址



class SQLAgent:
    def __init__(self, model=None, db_path="resultDB.db"):
        default_model = ConfigLoader().get_ollama_config().get("default_model", "deepseek-coder-v2:latest")
        self.model = model or default_model
        self.db_path = db_path
        print(f"🔧 [SQLAgent] 初始化，使用模型：{self.model}，資料庫路徑：{self.db_path}")
    
    def set_model(self, model_name):
        self.model = model_name
        print(f"✅ [SQLAgent] 模型已更新為：{self.model}")

    def _call_ollama_generate(self, prompt, options=None, system=None, model_override=None):
        """
        Call Ollama `/generate` endpoint with cloud→local fallback.
        使用三層 fallback（AI Builder → 雲端 Ollama → 本地 Ollama）
        雲端使用 OLLAMA_DEFAULT_MODEL，本地使用 OLLAMA_LOCAL_MODEL
        """
        try:
            reply = generate_with_ollama_fallback(
                prompt,
                # 不傳 model 參數，讓各層使用自己的默認模型
                system=system,
                options=options,
            )
            if not reply:
                print("⚠️ [SQLAgent] Ollama generate 回傳空白內容")
            return reply
        except Exception as e:
            print(f"⚠️ [SQLAgent] Ollama generate 異常: {e}")
            return None

    def _call_ollama_chat(self, messages):
        """Call Ollama `/chat` endpoint with cloud→local fallback."""
        try:
            reply = chat_with_ollama_fallback(messages, model=self.model)
            if not reply:
                print("⚠️ [SQLAgent] Ollama chat 回傳空白內容")
            return reply
        except Exception as e:
            print(f"⚠️ [SQLAgent] Ollama chat 異常: {e}")
            return None

    def _power_automate_enabled(self):
        return bool(POWERAUTOMATE_URL)

    # 拆解問題並分成兩部分，並使用 LLM 處理
    def _split_user_question(self, message, mode="default"):
        # Hybrid pipeline：用不同 prompt
        if mode == "hybrid":
            prompt = (
                "You are working with a **filtered pandas DataFrame** named 'FilterMetadata' that represents a subset of the original SQLite table.\n"
                "The available columns are:\n"
                "- id (text): Internal record ID, e.g., REC-20250101-0001\n"
                "- text (text): Full case description, includes issue and solution\n"
                "- subcategory (text): Issue type, e.g., 'Login', 'Teams'\n"
                "- component (text): Module or system component, e.g., 'AV_Conferencing'\n"
                "- affected_entity (text): Affected user role or feature, e.g., 'AV_MTR'\n"
                "- location (text): Site or region, e.g., 'TAIPEI-CLS'\n"
                "- opened (text): ISO timestamp (YYYY-MM-DDTHH:MM:SS), e.g., '2025-04-28T09:51:00'\n\n"
                "You are an expert assistant. Your task is to split the user's request into exactly two clean prompts:\n\n"
                "1. **Pandas Filter Prompt**:\n"
                "- A single-sentence instruction that asks an LLM (or an assistant) to generate a pandas query/filter.\n"
                "- Only describe what kind of filter or aggregation should be applied to the current DataFrame, using natural language.\n"
                "- Do NOT include actual pandas code, examples, markdown, or any explanation.\n\n"
                "2. **Analysis Prompt**:\n"
                "- A single-sentence instruction that asks an LLM to analyze or summarize the results of the pandas query/filter.\n"
                "- Ensure the analysis prompt matches the user's specific intent or goal as described in their question.\n"
                "- The analysis prompt should clearly reflect what insight or summary the user is seeking, not a generic instruction.\n"
                "- Again, do NOT include examples or long-winded descriptions.\n\n"
                "⚠️ Output format MUST be:\n"
                "Pandas Filter Prompt: <your instruction>\n"
                "Analysis Prompt: <your instruction>\n\n"
                "No other output. Do NOT include pandas code blocks, markdown, comments, or explanations.\n\n"
                "Example:\n"
                "User Question: \"Which sites had the most incidents last month in the currently filtered set?\"\n"
                "Pandas Filter Prompt: Filter the DataFrame to include only incidents from the last month, then count incidents by site.\n"
                "Analysis Prompt: Identify the sites with the highest incident counts in the filtered DataFrame.\n\n"
            )
        # 你可以根據需要加 hybrid 版 example
        else:
            prompt = (
                "You are working with a SQLite table named 'metadata' with the following columns:\n"
                "- id (text): Internal record ID, e.g., REC-20250101-0001\n"
                "- text (text): Full case description, includes issue and solution\n"
                "- subcategory (text): Issue type, e.g., 'Login', 'Teams'\n"
                "- component (text): Module or system component, e.g., 'AV_Conferencing'\n"
                "- affected_entity (text): Affected user role or feature, e.g., 'AV_MTR'\n"
                "- location (text): Site or region, e.g., 'TAIPEI-CLS'\n"
                "- opened (text): ISO timestamp (YYYY-MM-DDTHH:MM:SS), e.g., '2025-04-28T09:51:00'\n\n"
                "You are an expert assistant. Your task is to split the user's request into exactly two clean prompts:\n\n"
                "1. **SQL Query Prompt**:\n"
                "- A single-sentence instruction that asks an LLM to generate a SQL query.\n"
                "- Only describe what kind of SQL query should be created, using natural language.\n"
                "- Do NOT include actual SQL code, examples, markdown, or any explanation.\n\n"
                "2. **Analysis Prompt**:\n"
                "- A single-sentence instruction that asks an LLM to analyze the results of the SQL query.\n"
                "- Ensure the analysis prompt matches the user's specific intent or goal as described in their question.\n"
                "- The analysis prompt should clearly reflect what insight or summary the user is seeking, not a generic instruction.\n"
                "- Again, do NOT include examples or long-winded descriptions.\n\n"
                "⚠️ Output format MUST be:\n"
                "SQL Query Prompt: <your instruction>\n"
                "Analysis Prompt: <your instruction>\n\n"
                "No other output. Do NOT include SQL code blocks, markdown, comments, or explanations.\n\n"
                "Example:\n"
                "User Question: \"Which sites had the most incidents last month?\"\n"
                "SQL Query Prompt: Write an SQL query to count incidents by site for the last month.\n"
                "Analysis Prompt: Identify the sites with the highest incident counts in the query results.\n\n"
        )

        print("📝 [SQLAgent] 構造拆解問題的提示語句... (mode:", mode, ")")
        prompt_with_user = f"{prompt}\n\nUser Question: {message}\n\n"

        # ==== Step 1: 雲端 Ollama ====
        response = self._call_ollama_generate(prompt_with_user)
        if response:
            print("✅ [SQLAgent] 雲端 Ollama 拆分成功")
            if mode == "hybrid" and "Pandas Filter Prompt" in response and "Analysis Prompt" in response:
                filter_prompt = response.split("Pandas Filter Prompt")[1].split("Analysis Prompt")[0].strip()
                analysis_prompt = response.split("Analysis Prompt")[1].strip()
                return filter_prompt, analysis_prompt
            if mode != "hybrid" and "SQL Query Prompt" in response and "Analysis Prompt" in response:
                sql_query_prompt = response.split("SQL Query Prompt")[1].split("Analysis Prompt")[0].strip()
                analysis_prompt = response.split("Analysis Prompt")[1].strip()
                return sql_query_prompt, analysis_prompt
            print("⚠️ [SQLAgent] 雲端回傳格式不含預期關鍵字")

        # ==== Step 2: Power Automate（可選） ====
        if self._power_automate_enabled():
            try:
                payload = {"template": prompt, "userInput": message}
                res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
                if res.status_code == 200:
                    reply = res.json().get("response", "").strip()
                    if mode == "hybrid" and "Pandas Filter Prompt" in reply and "Analysis Prompt" in reply:
                        filter_prompt = reply.split("Pandas Filter Prompt")[1].split("Analysis Prompt")[0].strip()
                        analysis_prompt = reply.split("Analysis Prompt")[1].strip()
                        print("✅ Power Automate hybrid 拆分 prompt 成功")
                        return filter_prompt, analysis_prompt
                    if mode != "hybrid" and "SQL Query Prompt" in reply and "Analysis Prompt" in reply:
                        sql_query_prompt = reply.split("SQL Query Prompt")[1].split("Analysis Prompt")[0].strip()
                        analysis_prompt = reply.split("Analysis Prompt")[1].strip()
                        print("✅ Power Automate 拆分 prompt 成功")
                        return sql_query_prompt, analysis_prompt
                else:
                    print(f"⚠️ Power Automate HTTP 回應錯誤：{res.status_code}")
            except Exception as e:
                print(f"❌ Power Automate call fail: {e}")
        else:
            print("ℹ️ Power Automate URL 未設定，略過此步驟")

        return None, None




    def _build_prompt(self, user_question, mode="default"):
        today = datetime.now().strftime("%Y-%m-%d")
        one_week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        one_month_ago = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        one_year_ago = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")

        if mode == "hybrid":
            schema_info = f"""
            You are an expert data analyst.
            Today is {today}.

            You are working with a filtered pandas DataFrame named 'FilterMetadata'
            that represents a subset of the original SQLite table.

            Columns:
            - id (text): Internal record ID, e.g., REC-20250101-0001
            - text (text): Full case description, includes issue and solution
            - subcategory (text): Issue type, e.g., 'Login', 'Teams'
            - component (text): Module or system component, e.g., 'AV_Conferencing'
            - affected_entity (text): Affected user role or feature, e.g., 'AV_MTR'
            - location (text): Site or region, e.g., 'TAIPEI-CLS'
            - opened (text): ISO timestamp (YYYY-MM-DDTHH:MM:SS), e.g., '2025-04-28T09:51:00'

            If the user question includes time phrases like 'recent', 'last month', 'last week', 'last year', '近一個月', '近一週', or '近一年',
            your filter **should** use pandas query syntax with time expressions such as:
            - '近一週', 'last week' → opened >= '{one_week_ago}'
            - '近一個月', 'last month', 'recent' → opened >= '{one_month_ago}'
            - '近一年', 'last year' → opened >= '{one_year_ago}'
            
            - For any string matching or filtering involving text columns (such as subcategory, location, component, affected_entity), always use case-insensitive matching.  
            - This can be done by converting both the DataFrame column and the query string to lowercase with `.str.lower()`, or by using `.str.contains(..., case=False)` for partial matches.

            Please output a single-sentence description of what kind of pandas filter or aggregation
            should be applied to the current DataFrame. Do **not** include pandas code, markdown, or explanation.
            """

            prompt = f"{schema_info}\n\nUser question: {user_question}\nFilter:"
            print("📝 [DataFrameAgent] 構造 pandas filter 提示語句... (mode: hybrid)\n\n", prompt)
            return prompt

        else:
            schema_info = f"""
            You are an expert data analyst.
            Today is {today}.

            You are working with the following SQLite table named 'metadata':

            Columns:
            - id (text): Internal record ID, e.g., REC-20250101-0001
            - text (text): Full case description, includes issue and solution
            - subcategory (text): Issue type, e.g., 'Login', 'Teams'
            - component (text): Module or system component, e.g., 'AV_Conferencing'
            - affected_entity (text): Affected user role or feature, e.g., 'AV_MTR'
            - location (text): Site or region, e.g., 'TAIPEI-CLS'
            - opened (text): ISO timestamp (YYYY-MM-DDTHH:MM:SS), e.g., '2025-04-28T09:51:00'

            If the user question includes time phrases like 'recent', 'last month', 'last week', 'last year', '近一個月', '近一週', or '近一年',
            your SQL **should** add a WHERE clause such as:
            - '近一週', 'last week' → opened >= '{one_week_ago}'
            - '近一個月', 'last month', 'recent' → opened >= '{one_month_ago}'
            - '近一年', 'last year' → opened >= '{one_year_ago}'

            You may also use SQL date functions like DATE('now', '-1 month') if preferred.
            
            **IMPORTANT:**
            For any SQL WHERE clause that compares text columns (such as subcategory, location, component, affected_entity), **always add `COLLATE NOCASE`** to make the comparison case-insensitive.  
            For example:  
            WHERE subcategory = 'help with set up' COLLATE NOCASE
            
            Use only SQLite-compatible SQL syntax.

            Please write an SQL query (SELECT ...) that provides aggregated information based on the columns and relevant filtering if the user's question requests it.
            Output only the SQL code. Do **not** include explanation, comments, markdown, or formatting. Do **not** use code blocks.
            """

            prompt = f"{schema_info}\n\nUser question: {user_question}\nSQL:"
            print("📝 [SQLAgent] 構造 SQL 提示語句... (mode: default)\n\n", prompt)
            return prompt

    
    def _generate_sql(self, prompt, max_retry=5):
        """
        根據 prompt 自動產生 SQL，遇錯自動呼叫 LLM 修復，最多重試 max_retry 次。
        回傳最後一次成功的 SQL code（或全部重試失敗時的最後一版）。
        """
        attempt = 0
        last_sql_code = None
        last_error = None
        current_prompt = prompt
        repair_mode = False

        while attempt < max_retry:
            print(f"🔄---------------------------------------------------------------------------------------------------------------------- SQL 產生與查詢，第 {attempt+1} 次嘗試...（修復模式: {repair_mode}）----------------------------------------------------------------------------------------------------------------------")
            # Step 1: 產生 SQL code
            raw_sql = self._call_ollama_generate(current_prompt)
            if raw_sql:
                print("----------------------------------------------------------------------------------------------------------------------✅ 雲端 Ollama 產生 SQL 查詢----------------------------------------------------------------------------------------------------------------------")
            elif self._power_automate_enabled():
                try:
                    payload = {"template": current_prompt, "userInput": ""}
                    res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=120)
                    if res.status_code == 200:
                        reply = res.json().get("response", "").strip()
                        if "SELECT" in reply:
                            print("----------------------------------------------------------------------------------------------------------------------✅ Power Automate 產生 SQL 查詢----------------------------------------------------------------------------------------------------------------------")
                            raw_sql = reply
                    if not raw_sql:
                        print("----------------------------------------------------------------------------------------------------------------------⚠️ Power Automate HTTP 回應錯誤或格式不符----------------------------------------------------------------------------------------------------------------------")
                except Exception as e:
                    print(f"❌ Power Automate call fail: {e}")
            else:
                print("ℹ️ Power Automate URL 未設定，無法使用備援")
            
            # Step 2: 萃取 SQL 指令
            sql_code = self._extract_sql(raw_sql) if raw_sql else None
            if not sql_code:
                print("⚠️ LLM 回傳格式異常，無法萃取 SQL")
                last_sql_code = None
                last_error = "LLM 回傳格式異常"
                break  # 萃取不到就不用 retry 了
            last_sql_code = sql_code

            # Step 3: 嘗試執行 SQL
            df = self._run_sql(sql_code)
            if df is not None:
                print(f"----------------------------------------------------------------------------------------------------------------------✅ SQL 查詢第 {attempt+1} 次成功！----------------------------------------------------------------------------------------------------------------------")
                return sql_code  # 成功就直接 return SQL code
            else:
                # Step 4: 組裝修復 prompt（修復模式開啟）
                print(f"----------------------------------------------------------------------------------------------------------------------❌ SQL 查詢第 {attempt+1} 次失敗，進入修復模式----------------------------------------------------------------------------------------------------------------------")
                # 取得錯誤訊息（為保險直接 try except）
                try:
                    _ = pd.read_sql_query(sql_code, sqlite3.connect(self.db_path))
                except Exception as e:
                    sql_error = str(e)
                else:
                    sql_error = "Unknown SQL error"
                last_error = sql_error

                # 下次要用的修復 prompt
                current_prompt = (
                    f"Below is the SQL query previously generated:\n"
                    f"{sql_code}\n\n"
                    f"The following error occurred when executing the query:\n"
                    f"{sql_error}\n\n"
                    f"Here is the original instruction for the SQL generation task:\n"
                    f"{prompt}\n\n"
                    "Please revise and regenerate ONLY the corrected SQL query, as plain text, to properly fulfill the original instruction and avoid the above error. "
                    "Do NOT include any explanations, formatting, code block markers, or markdown—output the corrected SQL query as plain text only. "
                    "The output must begin directly with 'SELECT' and end with ';', containing no extra text."
                )
                repair_mode = True
                attempt += 1

        print("----------------------------------------------------------------------------------------------------------------------🔴 SQL 自動修復結束，全部都失敗----------------------------------------------------------------------------------------------------------------------")
        print(f"最後一個 SQL code:\n{last_sql_code}\n最後錯誤：{last_error}")
        return last_sql_code  # 或 return None 讓主流程判斷

    # 抽取 SQL 指令
    def _extract_sql(self, text):
        print("----------------------------------------------------------------------------------------------------------------------🔍 [SQLAgent] 嘗試從模型回應中萃取 SQL 指令----------------------------------------------------------------------------------------------------------------------")

        # 嘗試抓 ```sql 區塊
        code_block_match = re.search(r"```sql\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if code_block_match:
            sql_code = code_block_match.group(1).strip()
            print("✅ 偵測到 ```sql 區塊，成功抽取 SQL。")
            return sql_code

        # 否則抓第一段 SELECT 語句
        select_match = re.search(r"(SELECT\s.+?;)", text, re.IGNORECASE | re.DOTALL)
        if select_match:
            sql_code = select_match.group(1).strip()
            print("✅ 成功抽取 SELECT 開頭的 SQL。")
            return sql_code

        # fallback：抓包含 FROM 的段落
        fallback_match = re.search(r"(SELECT.+FROM.+?)(\n|$)", text, re.IGNORECASE | re.DOTALL)
        if fallback_match:
            sql_code = fallback_match.group(1).strip()
            print("⚠️ 從 fallback 抽取 SQL 成功（但可能不完整）。")
            return sql_code

        print("----------------------------------------------------------------------------------------------------------------------⚠️ 無法抽取 SQL，原始輸出如下----------------------------------------------------------------------------------------------------------------------")
        print(text)
        return ""
    
    # 執行 SQL 查詢
    def _run_sql(self, query, params=None):
        cleaned_query = (query or "").strip()
        if not cleaned_query:
            raise ValueError("SQL query cannot be empty.")

        if self.db_path not in (None, "", ":memory:") and not os.path.exists(self.db_path):
            raise FileNotFoundError(f"Database not found: {self.db_path}")

        params = params or None

        # Prevent accidental execution when placeholders exist but no parameters supplied
        if params is None and "?" in cleaned_query:
            print("⚠️ 偵測到未綁定參數的查詢，為避免 SQL Injection，回傳空結果。")
            return pd.DataFrame()

        print("----------------------------------------------------------------------------------------------------------------------🔍 [SQLAgent] 正在連線到 SQLite 資料庫----------------------------------------------------------------------------------------------------------------------")
        print("要拿來查詢的SQLCode\n\n", cleaned_query)

        conn = sqlite3.connect(self.db_path)
        try:
            print("----------------------------------------------------------------------------------------------------------------------🔍 [SQLAgent] 正在查詢----------------------------------------------------------------------------------------------------------------------")
            df = pd.read_sql_query(cleaned_query, conn, params=params)
            if "id" in df.columns and df["id"].dtype == object:
                if df["id"].str.fullmatch(r"\d+").all():
                    df["id"] = df["id"].astype(int)
            print(f"----------------------------------------------------------------------------------------------------------------------✅ 查詢成功，共 {len(df)} 筆結果。----------------------------------------------------------------------------------------------------------------------")
            return df
        except DatabaseError as exc:
            message = str(exc)
            lower_msg = message.lower()
            if "syntax error" in lower_msg:
                raise sqlite3.OperationalError(message) from exc
            if "incorrect number of bindings supplied" in lower_msg:
                print("⚠️ 發現參數數量不符，回傳空結果以確保資料庫安全。")
                return pd.DataFrame()
            raise
        finally:
            conn.close()
        
        
    def _generate_pandas_filter(self, prompt, FilterMetadata=None ,max_retry=5):  # pragma: no cover
        """
        根據描述 prompt，自動產生 pandas filter code 字串，最多 retry 修復 max_retry 次
        """
        attempt = 0
        last_code = None
        last_error = None
        current_prompt = prompt
        repair_mode = False

        while attempt < max_retry:
            print(f"----------------------------------------------------------------------------------------------------------------------🔄 pandas filter 產生與查詢，第 {attempt+1} 次嘗試...（修復模式: {repair_mode}）----------------------------------------------------------------------------------------------------------------------")
            filter_prompt = (
                "You are a Python and pandas expert. You are working with a pandas DataFrame named FilterMetadata.\n"
                "The DataFrame has the following columns (with dtypes and example values):\n"
                "- id (int): Internal case ID, e.g., 40125246\n"
                "- text (str): Full case description, includes issue and solution\n"
                "- subcategory (str): Issue type, e.g., 'Login', 'Teams'\n"
                "- component (str): Module or system component, e.g., 'AV_Conferencing'\n"
                "- affected_entity (str): Affected user role or feature, e.g., 'AV_MTR'\n"
                "- location (str): Site or region, e.g., 'TAIPEI-CLS'\n"
                "- opened (datetime64[ns]): Datetime of case opened, e.g., '2025-04-28 09:51:00'\n"
                "\n"
                "Assume the 'opened' column is already converted to pandas datetime using pd.to_datetime.\n"
                "\n"
                "Requirements:\n"
                "- The DataFrame is named **FilterMetadata**.\n"
                "- The code MUST be valid, executable Python code. It should NOT include comments, markdown, explanation, or any extra output.\n"
                "- The code should assign the filtered or aggregated result back to **FilterMetadata** (for example: FilterMetadata = FilterMetadata[...] or FilterMetadata = FilterMetadata.groupby(...).agg(...)).\n"
                "- The code should only contain standard pandas filtering, sorting, or aggregation logic as needed. Do NOT include print, display, or visualization.\n"
                "- If the description includes a time window (like 'last week', '近一週', 'last month', 'recent'), use the 'opened' column and compare with appropriate date strings or pandas time logic.\n"
                "- Output only the code, no explanation or extra text.\n\n"
                f"Description: {current_prompt}\n"
                "Code:"
            )
            # ==== Step 1: 雲端 Ollama ====
            raw_code = self._call_ollama_generate(filter_prompt)
            if raw_code:
                print("📥 雲端 Ollama 產出 pandas code：\n\n", raw_code)

            # ==== Step 2: Power Automate（可選） ====
            if not raw_code and self._power_automate_enabled():
                try:
                    url = POWERAUTOMATE_URL
                    payload = {
                        "template": filter_prompt,
                        "userInput": ""
                    }
                    res = requests.post(url, json=payload, timeout=120)
                    if res.status_code == 200:
                        reply = res.json().get("response", "").strip()
                        print("🟦 [Power Automate] 回傳內容:\n\n", reply)
                        if "FilterMetadata" in reply:
                            print("----------------------------------------------------------------------------------------------------------------------✅ Power Automate 產生 pandas 查詢成功----------------------------------------------------------------------------------------------------------------------")
                            raw_code = reply
                    if not raw_code:
                        print("----------------------------------------------------------------------------------------------------------------------⚠️ Power Automate HTTP 回應錯誤或格式不符----------------------------------------------------------------------------------------------------------------------")
                except Exception as e:
                    print(f"❌ Power Automate call fail: {e}")
            elif not raw_code:
                print("ℹ️ Power Automate URL 未設定，略過此步驟")

            # Step 2: 萃取 code
            code = self._extract_pandas_filter_code(raw_code) if raw_code else None
            if not code:
                print("----------------------------------------------------------------------------------------------------------------------⚠️ LLM 回傳格式異常，無法萃取 pandas code----------------------------------------------------------------------------------------------------------------------")
                last_code = None
                last_error = "LLM 回傳格式異常"
                break
            last_code = code
            # Step 3: 執行
            try:
                result_df = self._run_pandas_filter(FilterMetadata, code)
                # 如果沒拋出 exception, result_df 不是 None 代表成功
                if result_df is not None:
                    print(f"----------------------------------------------------------------------------------------------------------------------✅ pandas 查詢第 {attempt+1} 次成功！----------------------------------------------------------------------------------------------------------------------")
                    return code  # or return result_df, code
                else:
                    error_msg = "No exception, but returned None (可能執行失敗但沒丟出 exception或是根本前面沒資料)"
            except Exception as e:
                error_msg = str(e)

            last_error = error_msg


            # 測試 code 能不能執行（你可以實際用 _run_pandas_filter(df, code)）
            # 假設呼叫端來試
            # 如果這裡有 df，可以如下（否則交給外層 run 時判斷錯誤，然後組修復 prompt 再丟回來 retry）
            # result = self._run_pandas_filter(df, code)
            # if result is not None:
            #     return code
            # else:
            #     ...

            # Step 4: 若失敗自動修復
            print(f"----------------------------------------------------------------------------------------------------------------------❌ pandas code 第 {attempt+1} 次失敗，進入修復模式----------------------------------------------------------------------------------------------------------------------")
            current_prompt = (
                f"Below is the pandas code previously generated:\n"
                f"{code}\n\n"
                f"The following error occurred when executing the code:\n"
                f"{last_error}\n\n"
                f"Here is the original instruction for the pandas filter task:\n"
                f"{prompt}\n\n"
                "Please revise and regenerate ONLY the corrected pandas code, as plain text, to properly fulfill the original instruction and avoid the above error. "
                "Do NOT include any explanations, formatting, code block markers, or markdown—output the corrected pandas code as plain text only. "
                "The output must begin directly with 'FilterMetadata' and be a valid Python statement."
            )
            repair_mode = True
            attempt += 1

        print("----------------------------------------------------------------------------------------------------------------------🔴 pandas filter 自動修復結束，全部都失敗----------------------------------------------------------------------------------------------------------------------")
        print(f"----------------------------------------------------------------------------------------------------------------------最後一個 pandas code:\n\n{last_code}\n\n最後錯誤：{last_error}----------------------------------------------------------------------------------------------------------------------")
        return last_code  # 或 None


    def _extract_pandas_filter_code(self, text):
        """
        從 LLM 回覆中抓出 pandas filter code（支援有無 code block、純 code、一行多行都可）
        """
        print("----------------------------------------------------------------------------------------------------------------------🔍 嘗試從模型回應中萃取 pandas filter code----------------------------------------------------------------------------------------------------------------------")
        # 嘗試抓 ```python 區塊
        code_block_match = re.search(r"```python\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if code_block_match:
            code = code_block_match.group(1).strip()
            print("----------------------------------------------------------------------------------------------------------------------✅ 偵測到 ```python 區塊，成功抽取 pandas code。----------------------------------------------------------------------------------------------------------------------")
            return code
        # 嘗試抓包含 FilterMetadata 的行
        for line in text.splitlines():
            if "FilterMetadata" in line:
                code = line.strip()
                print("----------------------------------------------------------------------------------------------------------------------✅ 偵測到 FilterMetadata 開頭的 code。----------------------------------------------------------------------------------------------------------------------")
                return code
        # fallback: 直接回傳全字串
        print("----------------------------------------------------------------------------------------------------------------------⚠️ 無法抽取明確 code，原始輸出如下：----------------------------------------------------------------------------------------------------------------------")
        print(text)
        return text.strip()
    
    def _run_pandas_filter(self, df, code):
        code = (code or "").strip()
        if not code:
            raise ValueError("Pandas code cannot be empty.")

        print(f"----------------------------------------------------------------------------------------------------------------------⚡️ 執行 pandas code:\n\n{code}----------------------------------------------------------------------------------------------------------------------")
        local_vars = {"FilterMetadata": df.copy(), "pd": pd}

        try:
            # 嘗試將表達式視為可回傳結果的語句（支援 FilterMetadata[...]、groupby 等）
            result = eval(code, {"pd": pd}, local_vars)
        except SyntaxError:
            result = None
        except NameError:
            result = None
        except Exception as exc:
            print("❌ pandas eval 失敗：\n\n", exc)
            raise

        if result is None:
            try:
                exec(code, {"pd": pd}, local_vars)
                result = local_vars.get("FilterMetadata")
            except Exception as exc:
                print("❌ 查詢失敗：\n\n", exc)
                raise

        if isinstance(result, pd.Series):
            result = result.to_frame()

        if not isinstance(result, pd.DataFrame):
            raise ValueError("Pandas filter must return a DataFrame.")

        print(f"----------------------------------------------------------------------------------------------------------------------✅ 查詢成功，共 {len(result)} 筆結果。----------------------------------------------------------------------------------------------------------------------")
        return result



            
    
        # ---------- 人類摘要 ----------
    def _summarize_sql(self, df):  # pragma: no cover
        if df.empty:
            return "📭 No data found."

        print("----------------------------------------------------------------------------------------------------------------------📝 [SQLAgent] 正在生成 SQL 結果摘要----------------------------------------------------------------------------------------------------------------------")
        print(f"📊 資料筆數：{len(df)}")

        preview_df = df.copy()
        for col in preview_df.columns:
            if preview_df[col].dtype == "object":
                preview_df[col] = (
                    preview_df[col]
                    .astype(str)
                    .str.replace(r'\\n', '\n')
                )

        preview = preview_df.to_string(index=False)

        summary_prompt = (
            "你是一位資料分析師，請針對下列查詢結果撰寫重點摘要，列出重要趨勢、異常或建議：\n"
            f"{preview[:4000]}"
        )

        try:
            url = POWERAUTOMATE_URL or "http://localhost/mock-power-automate"
            payload = {
                "template": summary_prompt,
                "userInput": ""
            }
            response = requests.post(url, json=payload, timeout=30)
            if response.status_code == 200:
                body = response.json() or {}
                summary_text = body.get("response") or body.get("summary")
                if summary_text:
                    print("✅ 取得 LLM 摘要")
                    return summary_text
            print(f"⚠️ LLM 摘要失敗，狀態碼：{response.status_code}")
        except Exception as exc:
            print(f"⚠️ 呼叫 LLM 摘要失敗，改用預覽內容：{exc}")

        return preview 

    

    # ----------- LLM 動態 chunk size 計算 -----------
    # 估算每行資料的 token 數量
    # 這裡假設每個 token 約等於 4 個字元（這是 OpenAI 的估算）
    # 這個函數會計算 DataFrame 的平均行長度，並估算每行的 token 數量
    # 這個估算是粗略的，實際情況可能會有所不同，但可以作為一個起點

    def _estimate_tokens_per_row(self, df):
        csv_text = df.to_csv(index=False)
        avg_len = len(csv_text) / len(df) if len(df) > 0 else 1
        return int(avg_len / 4)
    
    # 根據模型名稱和保留的提示 token 數量計算動態 chunk size
    # 這個函數會根據模型的 token 限制和保留的提示 token 數量計算出合適的 chunk size
    # 這樣可以確保在處理大型 DataFrame 時不會超過模型的 token 限制
    # 這個函數會考慮模型的 token 限制、保留的提示 token 數量以及每行資料的平均 token 數量
    # 最後返回一個合適的 chunk size，確保不會超過模型的限制
    # 如果計算出的 chunk size 大於 DataFrame 的行數，則返回 DataFrame 的行數
    # 這樣可以確保在處理小型 DataFrame 時不會出現錯誤
    # 根據模型和資料量動態計算 chunk_size
    def _calculate_dynamic_chunk_size(self, df, prompt_reserve_tokens=500):
        model_token_limits = {
            "phi4-mini": 4096,
            "phi3:mini": 4096,
            "mistral": 8192,
            "orca2": 8192,
            "orca2-13b": 8192,
            "deepseek-coder:latest": 16384,
            "deepseek-coder-v2:latest": 16384,
        }
        max_tokens = model_token_limits.get(self.model, 4096)
        tokens_per_row = self._estimate_tokens_per_row(df)
        available_tokens = max_tokens - prompt_reserve_tokens
        # 🛡️ 為了輸出品質，再減 10 筆
        chunk_size = max(5, int(available_tokens / tokens_per_row) - 10)
        return min(chunk_size, len(df))
    
    # 將多個摘要分組並合併，確保不超過 token 限制
    # 這個函數用來將多個摘要分組並合併成更大的摘要
    # 它會將摘要分成多個組，每組的 token 數量不超過可用的 token 限制
    # 然後使用指定的模型來合併每組摘要
    # 如果合併後的摘要仍然超過 token 限制，則會遞迴地再次合併
    # 最後返回合併後的摘要
    # 如果只有一個合併後的摘要，則直接返回該摘要
    # 如果合併失敗，則會嘗試使用備用模型進行合併
    # 如果所有模型都失敗，則返回一個錯誤訊息
    # 📌 固定使用 8192 token 限制切 prompt，即使 fallback 模型上限更小（如 phi3）
    def _split_and_merge_summaries(self, summaries, token_limit=8192, prompt_reserve=500, is_top_level=True):  # pragma: no cover
        def estimate_token_count(text):
            return len(text) // 4

        fallback_models = ["orca2:13b", "nous-hermes2:10.7b", "phi3:mini"]
        available_tokens = token_limit - prompt_reserve
        grouped = []
        group = []
        token_count = 0

        for s in summaries:
            s_tokens = estimate_token_count(s)
            if token_count + s_tokens > available_tokens:
                grouped.append(group)
                group = [s]
                token_count = s_tokens
            else:
                group.append(s)
                token_count += s_tokens
        if group:
            grouped.append(group)

        def run_with_model(m, prompt):
            # 不再使用 model_override，讓三層 fallback 自動處理
            # (AI Builder → 雲端 Ollama → 本地 Ollama)
            reply = self._call_ollama_generate(prompt)
            if not reply:
                print(f"❌ 三層 fallback 全部失敗")
            return reply

        merged_chunks = []
        print(f"🔍 共分成 {len(grouped)} 組摘要，每組平均 {token_count / len(grouped):.2f} tokens")
        print("🧠 開始合併摘要...")
        for i, group in enumerate(grouped, 1):
            merge_prompt = (
                f"You are a data analyst. Carefully read the following group {i} of summaries. "
                "Your task is to merge all unique key points and important details from each summary into one concise, integrated summary. "
                "Do NOT omit or reinterpret any important fact or unique information. "
                "Do NOT invent or add content not present in the input. "
                "The final summary should be accurate, faithful to the input, and suitable for a technical report.\n\n"
            )
            for idx, s in enumerate(group, 1):
                merge_prompt += f"（摘要 {idx}）{s}\n\n"
            merge_prompt += "Please write a single summary paragraph that includes all critical and unique points from the input above."
            
            
            # ==== Step 1: 先 HTTP Request Power Automate 合併 ====
            try:
                url = POWERAUTOMATE_URL  # 記得要有
                payload = {
                    "template": merge_prompt,
                    "userInput": ""
                }
                res = requests.post(url, json=payload, timeout=120)
                if res.status_code == 200:
                    reply = res.json().get("response", "").strip()
                    if reply and len(reply) > 10:
                        print("✅ Power Automate 合併摘要成功")
                        merged_chunks.append(reply)
                        continue  # 跳過本地模型 fallback
                print("⚠️ Power Automate HTTP 合併失敗或內容太短，改用本地 LLM")
            except Exception as e:
                print(f"❌ Power Automate 合併 call fail: {e}")

            # ==== Step 2: fallback 本地 LLM chunk 合併 ====

            # 使用三層 fallback（AI Builder 已在上面嘗試過，這裡走 Ollama fallback）
            print(f"🧠 嘗試使用 Ollama 三層 fallback 進行合併摘要...")
            print(f"📥 Prompt Preview：{merge_prompt[:300]}{'...' if len(merge_prompt) > 300 else ''}")
            reply = run_with_model(None, merge_prompt)  # model 參數已無效，自動三層 fallback
            print(f"📥 回覆 Preview：{reply}{'...' if reply and len(reply) > 300 else ''}")

            # 不再需要 fallback_models 循環，三層 fallback 已經處理了所有情況
            merged_chunks.append(reply if reply else "❌ 本段摘要失敗")

        if len(merged_chunks) == 1:
            result = merged_chunks[0]
            if is_top_level:
                return f"📊 GPT 整合摘要如下：\n{result}"
            else:
                return result
        else:
            return self._split_and_merge_summaries(merged_chunks, token_limit, prompt_reserve, is_top_level=False)





    # 這個函數用來使用 LLM 對 SQL 查詢結果進行摘要
    # 它會將查詢結果分成多個 chunk，然後對每個 chunk 使用 LLM 進行摘要
    # 最後將所有 chunk 的摘要合併成一個最終的摘要
    # 如果查詢結果為空，則返回一個提示訊息
    # 如果 LLM 呼叫失敗，則會嘗試使用備用模型進行摘要
    # 如果所有模型都失敗，則返回一個錯誤訊息
    # 這個函數會根據模型的 token 限制和保留的提示 token 數量計算出合適的 chunk size
    # 這樣可以確保在處理大型 DataFrame 時不會超過模型的 token 限制
    # 它還會考慮每行資料的平均 token 數量，並根據這些資訊計算出合適的 chunk size
    # 最後返回一個合適的 chunk size，確保不會超過模型的限制
    # 使用 LLM 摘要 SQL 結果
    def _summarize_sql_with_llm(self, df, user_question_analysis_prompt):  # pragma: no cover
        print("----------------------------------------------------------------------------------------------------------------------🧠 [SQLAgent] 嘗試使用 LLM 進行 SQL 結果摘要----------------------------------------------------------------------------------------------------------------------")
        print(f"🧠 使用模型：{self.model}")
        print(f"📝 資料筆數：{len(df)}")

        if df.empty:
            return "📭 查無資料結果。"

        chunk_size = self._calculate_dynamic_chunk_size(df)
        print(f"📐 預估 chunk_size = {chunk_size} 筆（模型：{self.model}）")

        chunk_summaries = []

        for i in range(0, len(df), chunk_size):
            chunk = df.iloc[i:i+chunk_size]
            sample_csv = chunk.to_csv(index=False)
            if user_question_analysis_prompt:
                print(f"📝 前面有生成分析Prompt：\n\n{user_question_analysis_prompt} ")
                prompt = (
                    f"You are a data analyst. The following is data chunk {i//chunk_size+1}.\n"
                    f"{user_question_analysis_prompt}\n"
                    f"Here is the data:\n{sample_csv}\n\nSummary:"
                )
            else:
                print(f"📝 前面沒有有生成分析Prompt：\n\n{user_question_analysis_prompt} ")
                prompt = (
                    f"You are a data analyst. The following is data chunk {i//chunk_size+1}.\n"
                    f"Please analyze the most important characteristics and trends in the following data:\n\n{sample_csv}\n\nSummary:"
                )

            
            # ==== Step 1: 先 HTTP Request Power Automate 摘要 ====
            try:
                url = POWERAUTOMATE_URL
                payload = {
                    "template": prompt,
                    "userInput": ""
                }
                res = requests.post(url, json=payload, timeout=120)
                if res.status_code == 200:
                    reply = res.json().get("response", "").strip()
                    if reply and len(reply) > 10:
                        print(f"----------------------------------------------------------------------------------------------------------------------✅ Power Automate 摘要 chunk {i//chunk_size+1} 成功----------------------------------------------------------------------------------------------------------------------")
                        chunk_summaries.append(reply)
                        continue  # 跳過本地 LLM fallback
                print(f"----------------------------------------------------------------------------------------------------------------------⚠️ Power Automate chunk {i//chunk_size+1} 摘要失敗或內容太短，改用本地 LLM----------------------------------------------------------------------------------------------------------------------")
            except Exception as e:
                print(f"----------------------------------------------------------------------------------------------------------------------❌ Power Automate chunk {i//chunk_size+1} 摘要 call fail: {e}----------------------------------------------------------------------------------------------------------------------")

            # ==== Step 2: 雲端 Ollama 摘要 ====
            reply = self._call_ollama_generate(prompt)
            if reply:
                chunk_summaries.append(reply)
                print(f"----------------------------------------------------------------------------------------------------------------------✅ 第 {i//chunk_size+1} 段完成摘要----------------------------------------------------------------------------------------------------------------------")
            else:
                print(f"----------------------------------------------------------------------------------------------------------------------⚠️ 第 {i//chunk_size+1} 段摘要失敗，跳過----------------------------------------------------------------------------------------------------------------------")

        if not chunk_summaries:
            return self._summarize_sql(df)

        print("----------------------------------------------------------------------------------------------------------------------🧠 開始整合所有段落摘要----------------------------------------------------------------------------------------------------------------------")
        

        final_summary = self._split_and_merge_summaries(chunk_summaries)
        print("📝 整合摘要完成，長度：", len(final_summary))
        if final_summary:
            return final_summary
        else:
            print("----------------------------------------------------------------------------------------------------------------------⚠️ 合併摘要失敗，回傳各段摘要集合----------------------------------------------------------------------------------------------------------------------")
            return "\n\n".join(chunk_summaries)
        
    @staticmethod
    def review_llm_answer(user_question, combined, powerautomate_url, model=None):  # pragma: no cover
        review_prompt = f"""
        You are an objective quality control judge for an AI assistant. Your job is to strictly evaluate whether the following system answer fully and directly addresses the user's question.

        - If the answer is accurate, complete, and directly resolves the user's intent, reply ONLY with: Good
        - If the answer is incomplete, irrelevant, incorrect, or unclear, reply ONLY with: Bad
        


        Absolutely do NOT provide any other words, explanations, or formatting. Reply with exactly one of these two words: Good or Bad.

        User Question:
        {user_question}

        System Answer:
        {combined}
        """
        try:
            payload = {
                "template": review_prompt,
                "userInput": ""
            }
            res = requests.post(powerautomate_url, json=payload, timeout=60)
            if res.status_code == 200:
                result = res.json().get("response", "").strip().lower()
                print(f"🟦 LLM review response:\n\n {result}")
                if result.startswith("good"):
                    return True
                if result.startswith("bad"):
                    return False
                print("⚠️ Review LLM 格式不符，自動判定答案合格")
                return True
            else:
                print(f"⚠️ Review LLM 回應失敗，status={res.status_code}，自動判定答案合格")
                return True
        except Exception as e:
            print(f"⚠️ Review LLM 呼叫失敗，自動判定答案合格：{e}")
            
        # 雲端 Ollama fallback
        try:
            reply = generate_with_ollama_fallback(review_prompt, model=model)
            reply = (reply or "").strip().lower()
            print(f"📥 [雲端 Ollama Review 回應]：{reply}")
            if reply.startswith("good"):
                return True
            if reply.startswith("bad"):
                return False
            print("⚠️ [雲端 Review LLM] 格式不符，自動判定答案合格")
            return True
        except (OllamaConfigurationError, OllamaRequestError) as exc:
            print(f"⚠️ [雲端 Review LLM] 失敗：{exc}，自動判定答案合格")
            return True
        except Exception as e:
            print(f"❌ [雲端 Review LLM] 呼叫異常，自動判定答案合格：{e}")
            return True
        
    @staticmethod      
    def ask_ai_builder_summary_type(user_question):
        prompt = (
            "You are an expert helpdesk assistant. For the user's question below, reply ONLY with a single number (1 or 2):\n"
            "1 = The user is asking for detailed, raw data, specific records, or a full table of results (they want to see original SQL/query details, NOT a summary).\n"
            "2 = The user is asking for a summary, overview, key findings, analysis, trends, bullet-point insights, or any aggregated/condensed answer (they do NOT want all raw data).\n"
            "If you are unsure or the question asks for both, ALWAYS prefer 2.\n"
            "Do not provide any explanations, just reply with 1 or 2.\n"
            "Never reply with any words, symbols, code, or extra explanation—just 1 or 2.\n\n"
            "Examples:\n"
            "Q: List all records for Teams incidents in July.\nA: 1\n"
            "Q: Show the full table of login failures for AV devices.\nA: 1\n"
            "Q: Please export all raw data for this month.\nA: 1\n"
            "Q: Summarize common issues in Taipei last quarter.\nA: 2\n"
            "Q: What are the most frequent incident types in 2025?\nA: 2\n"
            "Q: Give a bullet-point summary of AV conference problems.\nA: 2\n"
            "Q: What are the trends or statistics for Teams login errors?\nA: 2\n"
            "Q: List records and also summarize main issues.\nA: 2\n"
            "\nUser question: " + user_question
        )

        if not POWERAUTOMATE_URL:
            print("⚠️ [AI Builder] 未設定 URL，summary_type 預設為 2（摘要）。")
            return "2"

        payload = {
            "template": prompt,
            "userInput": user_question
        }
        res = requests.post(POWERAUTOMATE_URL, json=payload, timeout=60)
        if res.status_code == 200:
            reply = res.json().get("response", "").strip()
            return reply
        return "2"  # fallback: 預設摘要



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

    def handle(self, user_question, memory=None, retry_count=0, max_retry=1, status_callback=None):  # pragma: no cover
        print("🟢----------------------------------------------------------------------------------------------------------------------🧠 [SQLAgent] 啟動 SQL 查詢流程-------------------------------------------------------------------------------------------------------------------- ")

        if not user_question:
            return "[SQL Agent 回覆]\n" +  "⚠️ 使用者問題為空，無法進行 SQL 查詢。"

        # Step 1: 拆解問題 (LLM call)
        self._emit_step(status_callback, "sql.split_question", "拆解問題", "ollama", "trying", "正在拆解使用者問題...")
        user_question_sql_prompt, user_question_analysis_prompt = self._split_user_question(user_question)
        if not user_question_sql_prompt or not user_question_analysis_prompt:
            self._emit_step(status_callback, "sql.split_question", "拆解問題", "ollama", "failed", "問題拆解失敗")
            return "[SQL Agent 回覆]\n" + "⚠️ 無法從 LLM 拆解使用者問題，請檢查模型設定或輸入格式。"
        self._emit_step(status_callback, "sql.split_question", "拆解問題", "ollama", "success", "問題拆解完成")

        # 1. 构造 SQL 提示
        sql_prompt = self._build_prompt(user_question_sql_prompt)

        # Step 2: 產生 SQL 查詢語句 (LLM call)
        self._emit_step(status_callback, "sql.generate_sql", "生成 SQL", "ollama", "trying", "正在生成 SQL 查詢...")
        raw_sql = self._generate_sql(sql_prompt)
        if not raw_sql:
            self._emit_step(status_callback, "sql.generate_sql", "生成 SQL", "ollama", "failed", "SQL 生成失敗")
            return "[SQL Agent 回覆]\n" + "⚠️ 無法從 LLM 生成有效 SQL 查詢語句。"
        self._emit_step(status_callback, "sql.generate_sql", "生成 SQL", "ollama", "success", "SQL 查詢生成完成")

        # 3. 抽取 SQL 指令
        sql_code = self._extract_sql(raw_sql)
        print("📝 [SQLAgent] 抽取的 SQL 指令：")
        if not sql_code:
            return "[SQL Agent 回覆]\n" +"⚠️ 無法從回應中擷取 SQL 指令。"

        # 4. 執行查詢
        df = self._run_sql(sql_code)
        if df is None or df.empty:
            return "[SQL Agent 回覆]\n" + "📭 查無資料結果，請調整條件後再試。"

        # Step 3: 用 AI Builder 決定摘要類型 (LLM call)
        self._emit_step(status_callback, "sql.summary_type", "決定摘要類型", "ai_builder", "trying", "正在決定摘要類型...")
        summary_type = self.ask_ai_builder_summary_type(user_question)
        self._emit_step(status_callback, "sql.summary_type", "決定摘要類型", "ai_builder", "success", f"摘要類型: {summary_type}")
        print(f"🟦 AI Builder 建議 summary 類型：{summary_type}")

        if summary_type == "1":
            # 5. 摘要結果（人類版）
            summary = self._summarize_sql(df)
            combined = (
                "[SQL Agent 回覆]\n" + summary.strip()
            )
            # Step 4: LLM review 判斷 (LLM call)
            if retry_count < max_retry:
                self._emit_step(status_callback, "sql.review", "審查答案", "ai_builder", "trying", "正在審查答案品質...")
                is_good = self.review_llm_answer(user_question, combined, POWERAUTOMATE_URL)
                if not is_good:
                    self._emit_step(status_callback, "sql.review", "審查答案", "ai_builder", "failed", "答案需要改進，重新執行")
                    print(f"⚠️ Review LLM 判定答案不夠好，重新執行流程（retry_count={retry_count+1}）")
                    return self.handle(user_question, memory=memory, retry_count=retry_count+1, max_retry=max_retry, status_callback=status_callback)
                self._emit_step(status_callback, "sql.review", "審查答案", "ai_builder", "success", "答案品質通過")
            else:
                print("⚠️ 已達到最大 retry 次數，不再進行 LLM review。")

            # 6. 如果有記憶體 agent，就存進 context
            if memory:
                memory.save("last_sql_summary", combined)

            return combined
        else:
            # Step 4: 用 LLM 摘要結果 (LLM call)
            self._emit_step(status_callback, "sql.summarize", "摘要結果", "ollama", "trying", "正在用 LLM 摘要查詢結果...")
            summaryByLLM = self._summarize_sql_with_llm(df, user_question_analysis_prompt)
            self._emit_step(status_callback, "sql.summarize", "摘要結果", "ollama", "success", "LLM 摘要完成")
            combined = (
                "[SQL Agent 回覆]\n" + summaryByLLM.strip()
            )
            # Step 5: LLM review 判斷 (LLM call)
            if retry_count < max_retry:
                self._emit_step(status_callback, "sql.review", "審查答案", "ai_builder", "trying", "正在審查答案品質...")
                is_good = self.review_llm_answer(user_question, combined, POWERAUTOMATE_URL)
                if not is_good:
                    self._emit_step(status_callback, "sql.review", "審查答案", "ai_builder", "failed", "答案需要改進，重新執行")
                    print(f"⚠️ Review LLM 判定答案不夠好，重新執行流程（retry_count={retry_count+1}）")
                    return self.handle(user_question, memory=memory, retry_count=retry_count+1, max_retry=max_retry, status_callback=status_callback)
                self._emit_step(status_callback, "sql.review", "審查答案", "ai_builder", "success", "答案品質通過")
            else:
                print("⚠️ 已達到最大 retry 次數，不再進行 LLM review。")

            # 6. 如果有記憶體 agent，就存進 context
            if memory:
                memory.save("last_sql_summary", combined)

            return combined
