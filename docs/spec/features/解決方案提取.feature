Feature: 解決方案提取
  作為IT人員
  我想要系統自動提取工單的解決方案
  以便參考歷史解決步驟

  Rule: 提取的解決方案必須包含具體步驟
    Example: 提取包含操作步驟的解決方案
      Given 工單解決記錄為 "重新啟動Teams應用程式,清除快取資料夾C:\Users\xxx\AppData\Roaming\Microsoft\Teams,重新登入帳號"
      When 系統提取解決方案
      Then 解決方案包含具體步驟
      And 解決方案可操作性驗證通過

  Rule: 使用AI判斷可操作性,無固定黑名單
    Example: AI判定無效描述
      Given 工單解決記錄為 "問題已解決"
      When 系統使用AI判斷可操作性
      Then AI判定為無具體步驟
      And 語意相似度 < 0.5 (與可操作樣板比對)
      And 判定為無效描述
      And 標記為無有效解決方案

    Example: AI判定模糊轉介描述無效
      Given 工單解決記錄為 "請聯繫IT部門協助處理"
      When 系統使用AI判斷可操作性
      Then AI判定為轉介而非解法
      And 判定為無效描述
      And 標記為無有效解決方案

    Example: AI判定包含具體步驟為有效
      Given 工單解決記錄為 "重新啟動設備並清除暫存檔"
      When 系統使用AI判斷可操作性
      Then AI判定包含具體操作
      And 語意相似度 >= 0.5 (與可操作樣板比對)
      And 判定為有效解決方案

    Note: 不使用固定黑名單,而是使用語意相似度與25個可操作樣板比對(見SmartScoring.py:219-245),閾值0.5

  Rule: 標記無有效解決方案的工單
    Example: 工單缺少解決方案
      Given 工單解決記錄為空字串
      When 系統提取解決方案
      Then 工單的solution欄位為 null
      And 系統記錄此工單無有效解決方案

  Rule: 使用AI語意相似度驗證可操作性
    Example: 具體操作步驟判定為可操作
      Given 解決方案為 "重新啟動系統並更新設定"
      When 系統使用BERT模型計算與可操作樣板的相似度
      Then 最高相似度 >= 0.5
      And 可操作性驗證通過
      And 解決方案保留

    Example: 模糊描述判定為不可操作
      Given 解決方案為 "稍後自動恢復正常"
      When 系統使用BERT模型計算與可操作樣板的相似度
      Then 最高相似度 < 0.5
      And 可操作性驗證失敗
      And 標記為無有效解決方案

    Note: 使用paraphrase-MiniLM-L6-v2模型,與25個英文可操作樣板計算cosine相似度,閾值0.5 (SmartScoring.py:214-262)
