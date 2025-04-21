# Repository Guidelines

## 專案結構與模組分工
`Analysis.py` 為 Flask 進入點，串接工單匯入、風險評估與前端介面。代理人流程集中在 `agents/`（如 `query_classifier_agent.py`、`semantic_agent.py`），維持單一職責並透過清楚的函式介面協作。GPT 連線與評分邏輯位於 `gpt_utils.py`、`gptChat.py`、`SmartScoring.py`。前端模板存於 `templates/`，靜態資源分散在 `static/css`、`static/js`、`static/charts`。知識庫工具（`build_kb.py`、`utils/kb_loader.py`）會在 `json_data/`、`excel_result_*`、`StorageAddress/` 產出檔案；相關新模組請放置於鄰近責任範圍以維持清晰分層。

## 建置、測試與開發指令
建議使用 Python 3.10 以上版本並建立虛擬環境：`python -m venv .venv` 後執行 `source .venv/bin/activate`（或 Windows 的 `.venv\\Scripts\\activate`）。以 `pip install -r requirements.txt` 安裝依賴，該檔案為 UTF-16 LE，pip 可直接解析。啟動整套服務請執行 `python run_analysis.py`，此指令會啟動 `Analysis.py` 並預熱嵌入模型。若更新 Excel 原始資料，記得執行 `python build_kb.py` 重建 FAISS 知識庫，操作前需關閉 Excel 以避免 COM 鎖檔。

## 程式風格與命名規範
統一使用四個空白縮排，函式與變數採 `snake_case`，類別採 `PascalCase`。將常數提升為模組層級，遇到複雜流程以精簡 docstring 補充脈絡。Jinja 模板請繼承 `templates/base.html`，避免在 HTML 內嵌腳本，並將共用 JavaScript 放在 `static/js`。新增 CLI 入口時務必加上 `if __name__ == "__main__"` 保護區塊。

## 測試指引
建議使用 `pytest`，在新建的 `tests/` 套件中依來源模組鏡像命名，例如 `tests/agents/test_semantic_agent.py`。大型 Excel／JSON 測試資料可透過 fixture 管理，並對外部服務（Power Automate、GPT API）進行 mock，以保持測試可重複。提交前執行 `pytest -q`，確保涵蓋新增代理人、SmartScoring 規則以及 FAISS 同步流程。

## Commit 與 Pull Request 準則
遵循既有 Git 歷史的精簡祈使語氣（常見如「新增…」、「提升…」、「check」），每個 commit 專注一個議題。建立 PR 時需摘要變更範圍、列出驗證步驟（如 `python run_analysis.py`、`pytest -q`）、註明設定或資料遷移需求，若調整前端模板請附上更新後截圖。記得連結相關任務並標示新環境變數或排程。

## 設定與資安注意事項
機密資訊由 `.env` 載入，不得提交 Power Automate URL、API Key 或 Flask `SECRET_KEY`。請透過工具更新 `StorageAddress/SyncAddress.json`，避免手動修改造成 Windows 路徑錯誤。分享紀錄前需清除敏感輸出（`excel_result_*`、`kb_log.txt`、`temp_opened_files/`），並在重建 FAISS 索引或調整 Excel 自動化需求時同步更新文檔。
