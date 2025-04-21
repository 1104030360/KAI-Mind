Feature: 工單聚類
  作為IT人員
  我想要系統自動將相似工單分組
  以便批次檢視與分析同類問題

  Rule: Rule-based聚類按configurationItem和aiCategory分組
    Example: 按配置項與AI分類分組
      Given 系統有底下工單
        | id | configurationItem | aiCategory |
        | INC001 | Microsoft Teams | 登入問題 |
        | INC002 | Microsoft Teams | 登入問題 |
        | INC003 | Microsoft Teams | 音訊問題 |
        | INC004 | Outlook | 郵件同步 |
      When 系統執行Rule-based聚類
      Then 生成 3 個聚類群組
        | configurationItem | aiCategory | 工單數量 |
        | Microsoft Teams | 登入問題 | 2 |
        | Microsoft Teams | 音訊問題 | 1 |
        | Outlook | 郵件同步 | 1 |

  Rule: 聚類後使用AI生成群集名稱(限制30字+省略號)
    Example: 基於群集內工單生成名稱
      Given 聚類群組包含底下工單
        | id | problem |
        | INC001 | Teams桌面應用無法登入 |
        | INC002 | Teams登入顯示憑證錯誤 |
        | INC003 | 無法進入Teams會議室 |
      When 系統生成群集名稱
      Then 群集名稱為 "Teams登入與認證問題"
      And 名稱長度 <= 30 字
      And 名稱具有業務可讀性

    Example: 超過30字時截斷並加省略號
      Given AI生成群集名稱為 "Microsoft Teams桌面應用程式登入與多因素認證相關問題" (35字)
      When 系統驗證群集名稱長度
      Then 截斷為前30字並加 "..."
      And 用於Excel檔名時確保檔案系統相容

    Note: 群集名稱限制30字,超過時截斷並加"...",確保檔名安全與UI顯示友善

  Rule: 每個聚類群組生成獨立Excel報表
    Example: 生成聚類報表檔案
      Given 聚類群組為 configurationItem="Microsoft Teams" aiCategory="登入問題"
      And 群組包含 5 筆工單
      When 系統生成聚類報表
      Then 建立檔案 "excel_result_Clustered/Microsoft Teams_登入問題_Clustered.xlsx"
      And 報表包含 5 筆工單明細
      And 報表包含AI生成的群集摘要工作表

    Example: 群集摘要工作表的內容結構
      Given 聚類報表已生成
      When 開啟群集摘要工作表
      Then 工作表包含以下欄位
        | 欄位名稱 | 說明 |
        | category | AI細緻分類 |
        | configItem | 配置項/系統模組 |
        | summary_summary | 問題摘要的總結(多筆工單的共通問題) |
        | solution_summary | 解決方案的總結(多筆工單的共通解法) |
      And 每個聚類群組對應一列資料
      And 摘要由AI分析群集內所有工單生成

    Note: 群集摘要提供群組層級的洞察,幫助IT人員快速理解同類問題的共性與解法

  Rule: Excel報表自動套用表格格式
    Example: 套用TableStyleMedium9格式
      Given 聚類報表包含工單資料
      When 系統格式化Excel檔案
      Then 套用表格樣式 "TableStyleMedium9"
      And 欄寬自動調整
      And 最大欄寬為 20 字元

  Rule: 相同批次工單使用相同背景色(固定2色交替)
    Example: 不同analysisTime批次交替上色
      Given 聚類報表包含底下工單
        | id | analysisTime |
        | INC001 | 2025-10-30T10:00:00 |
        | INC002 | 2025-10-30T10:00:00 |
        | INC003 | 2025-10-30T14:00:00 |
        | INC004 | 2025-10-30T14:00:00 |
      When 系統套用批次上色
      Then INC001和INC002背景色為 "#d9ffd9"
      And INC003和INC004背景色為 "#DAEBFF"

    Example: 超過2批次時循環使用
      Given 聚類報表包含3個不同批次
      When 系統套用批次上色
      Then 第1批次使用 "#d9ffd9"
      And 第2批次使用 "#DAEBFF"
      And 第3批次使用 "#d9ffd9" (循環回第1色)

    Note: 固定使用2種顏色交替(Analysis.py:611-614),淺綠#d9ffd9與淺藍#DAEBFF
