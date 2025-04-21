Feature: RAG對話查詢
  作為IT人員
  我想要透過自然語言查詢歷史工單
  以便快速找到相似案例與解決方案

  Rule: 系統自動判斷查詢類型
    Example: 結構化統計查詢分類為SQL
      Given IT人員輸入查詢 "最近一個月有多少Teams相關問題"
      When 系統分類查詢類型
      Then 查詢類型為 "SQL"
      And 分派給SQLAgent處理

    Example: 語意搜尋查詢分類為Semantic
      Given IT人員輸入查詢 "Teams音訊問題"
      When 系統分類查詢類型
      Then 查詢類型為 "Semantic"
      And 分派給SemanticAgent處理

    Example: 複合查詢分類為Hybrid
      Given IT人員輸入查詢 "最近一週的網路問題"
      When 系統分類查詢類型
      Then 查詢類型為 "Hybrid"
      And 分派給HybridAgent處理

  Rule: 端到端回應時間少於10秒(僅AI推理時間)
    Example: AI推理時間在10秒內
      Given IT人員輸入查詢 "Teams登入問題"
      When 系統開始處理查詢
      Then AI推理時間 < 10 秒
      And AI推理時間包含: 查詢分類、模型呼叫、結果生成
      And 不包含: FAISS檢索時間、網路傳輸時間、前端渲染時間

    Example: 測量範圍僅限AI模型處理
      Given 效能測試範圍為AI推理階段
      When 計算端到端時間
      Then 測量從LLM請求開始到LLM回應結束
      And 不測量知識庫檢索與資料載入時間

  Rule: 支援對話上下文最多10輪歷史
    Example: 基於歷史對話進行追問
      Given 對話歷史包含底下訊息
        | role | content |
        | user | Teams相關問題 |
        | assistant | 找到15筆Teams問題... |
      And IT人員輸入追問 "其中登入失敗的有幾筆"
      When 系統處理追問
      Then 系統參考對話歷史
      And 理解"其中"指的是前一次查詢結果
      And 分派給FollowupAgent處理

  Rule: 語意搜尋檢索召回率≥95% (前20筆,使用人工標註測試集)
    Example: 人工標註測試集定義
      Given 測試集包含100組查詢與相關工單的人工標註
      And 每組標註包含: 查詢文本、相關工單ID清單、相關性評分(1-5分)
      When 系統執行召回率評估
      Then 使用FAISS檢索前20筆結果
      And 計算命中相關工單的比例

    Example: 召回率計算
      Given 測試集查詢 "Teams音訊問題"
      And 人工標註相關工單為 [INC001, INC002, INC003, INC004, INC005]
      When 系統檢索前20筆結果
      Then 前20筆包含 [INC001, INC002, INC003, INC004, INC005] 共5筆
      And 召回率為 100% (5/5)

    Example: 召回率不達標
      Given 測試集查詢返回召回率為 92%
      When 評估召回率目標
      Then 未達到95%目標
      And 需調整檢索參數或模型

    Note: 使用100組人工標註查詢與相關工單作為測試集,定期評估召回率確保檢索品質

  Rule: 長查詢自動增加top-k數量(使用AI Builder動態判斷)
    Example: 短查詢使用最小top-k
      Given IT人員輸入查詢 "Teams問題"
      And 查詢長度為 6 字
      When AI Builder分類查詢複雜度
      Then 查詢類型為 "具體查詢"
      And top-k數量為 30

    Example: 模糊查詢使用中等top-k
      Given IT人員輸入查詢 "網路相關問題"
      When AI Builder分類查詢複雜度
      Then 查詢類型為 "模糊查詢"
      And top-k數量為 40

    Example: 長查詢或摘要需求使用最大top-k
      Given IT人員輸入查詢 "請找出所有與Microsoft Teams桌面應用程式登入相關且發生在最近三個月內的問題工單,並且這些問題最終都有被成功解決的案例"
      And 查詢長度為 65 字
      When AI Builder分類查詢複雜度
      Then 查詢類型為 "摘要報告"
      And top-k數量為 50

    Note: AI Builder根據查詢語意複雜度動態決定top-k,不採用固定公式映射

  Rule: 檢索結果使用Cross-Encoder重排序(ms-marco-MiniLM-L-6-v2模型)
    Example: FAISS初步檢索後精準排序
      Given FAISS使用 all-MiniLM-L6-v2 模型檢索
      And FAISS檢索返回底下結果
        | id | faiss_score |
        | INC001 | 0.85 |
        | INC002 | 0.80 |
        | INC003 | 0.78 |
      When 系統使用Cross-Encoder重排序
      Then 使用 ms-marco-MiniLM-L-6-v2 模型
      And 返回重排序後結果
        | id | rerank_score |
        | INC002 | 0.92 |
        | INC001 | 0.88 |
        | INC003 | 0.75 |

    Note: Cross-Encoder與FAISS的Bi-Encoder使用不同模型,雙模型協作以平衡速度與準確性

  Rule: SQL生成失敗時自動重試最多5次(所有錯誤類型)
    Example: 語法錯誤自動修正
      Given IT人員查詢 "統計各配置項數量"
      And SQLAgent生成SQL "SELECT configurationItem COUNT(*) FROM metadata"
      And SQL執行失敗因為語法錯誤
      When 系統自動修正SQL
      Then 重試次數增加 1
      And 生成修正後SQL "SELECT configurationItem, COUNT(*) FROM metadata GROUP BY configurationItem"
      And SQL執行成功

    Example: 達到最大重試次數後失敗
      Given IT人員查詢內容無法轉換為SQL
      And 系統已重試 5 次
      When 系統嘗試第6次生成SQL
      Then 操作失敗
      And 系統返回錯誤訊息 "無法生成有效的SQL查詢"

    Example: 所有錯誤類型均重試
      Given SQL執行失敗
      And 錯誤類型可能為: 語法錯誤、表不存在、欄位不存在、超時等
      When 系統處理錯誤
      Then 所有錯誤類型均觸發重試
      And 重試次數上限為 5 次
      And 不區分可修正與不可修正錯誤

  Rule: 防止危險SQL操作(僅禁止DROP、DELETE、UPDATE)
    Example: 拒絕DROP操作
      Given SQLAgent生成SQL包含 "DROP TABLE"
      When 系統驗證SQL安全性
      Then 操作失敗
      And 系統拒絕執行
      And 返回錯誤訊息 "不允許的SQL操作"

    Example: 拒絕DELETE操作
      Given SQLAgent生成SQL包含 "DELETE FROM"
      When 系統驗證SQL安全性
      Then 操作失敗
      And 返回錯誤訊息 "不允許的SQL操作"

    Example: 拒絕UPDATE操作
      Given SQLAgent生成SQL包含 "UPDATE metadata SET"
      When 系統驗證SQL安全性
      Then 操作失敗
      And 返回錯誤訊息 "不允許的SQL操作"

    Example: 允許SELECT查詢
      Given SQLAgent生成SQL "SELECT * FROM metadata LIMIT 10"
      When 系統驗證SQL安全性
      Then 驗證通過
      And SQL可正常執行

  Rule: 對話記錄自動儲存
    Example: 每輪對話後儲存記錄
      Given 對話ID為 "chat_20251030_143000"
      And IT人員發送訊息 "Teams問題"
      And 系統回覆 "找到10筆相關問題"
      When 對話輪次完成
      Then 儲存對話記錄到 "chat_history/chat_20251030_143000.json"
      And 記錄包含使用者訊息
      And 記錄包含助理回覆

  Rule: 支援載入歷史會話繼續對話
    Example: 載入舊會話繼續對話
      Given 歷史會話 "chat_20251029_100000" 包含 5 輪對話
      When IT人員載入該會話
      Then 顯示歷史對話內容
      And 允許繼續提問
      And 新對話追加到該會話檔案
