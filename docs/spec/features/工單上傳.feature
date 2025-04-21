Feature: 工單上傳
  作為IT人員
  我想要上傳Excel工單檔案
  以便系統自動分析工單內容

  Rule: 檔案格式必須為.xlsx
    Example: 上傳合法的Excel檔案
      Given IT人員準備了一個檔案 "incidents.xlsx"
      And 該檔案格式為 ".xlsx"
      When IT人員上傳檔案
      Then 檔案上傳成功
      And 系統顯示檔案預覽

    Example: 上傳非法格式檔案
      Given IT人員準備了一個檔案 "incidents.csv"
      And 該檔案格式不是 ".xlsx"
      When IT人員上傳檔案
      Then 操作失敗

  Rule: 檔案大小不可超過10MB
    Example: 上傳大小符合限制的檔案
      Given IT人員準備了一個檔案 "incidents.xlsx"
      And 該檔案大小為 8388608 bytes
      When IT人員上傳檔案
      Then 檔案上傳成功

    Example: 上傳超過大小限制的檔案
      Given IT人員準備了一個檔案 "large_incidents.xlsx"
      And 該檔案大小為 15728640 bytes
      When IT人員上傳檔案
      Then 操作失敗
      And 系統顯示錯誤訊息包含 "檔案超過10MB"

  Rule: 上傳成功後顯示前10筆資料預覽(動態顯示所有欄位)
    Example: 檔案包含超過10筆資料
      Given IT人員準備了一個檔案 "incidents.xlsx"
      And 該檔案包含 50 筆工單資料
      And Excel包含欄位 ["id", "problem", "opened", "configurationItem", "location", "description"]
      When IT人員上傳檔案
      Then 檔案上傳成功
      And 系統顯示預覽包含 10 筆資料
      And 預覽動態顯示所有Excel欄位

    Note: 預覽顯示所有Excel欄位內容,動態根據檔案調整,不限定固定欄位

  Rule: 系統應偵測重複檔案內容(基於工單ID集合)
    Example: 上傳與歷史檔案內容重複的檔案
      Given 系統已存在檔案 "incidents_old.xlsx" 包含工單ID集合 [INC001, INC002, INC003, INC004, INC005]
      And IT人員準備了一個檔案 "incidents_new.xlsx" 包含工單ID集合 [INC001, INC002, INC003, INC004, INC006]
      And 兩個檔案的工單ID重複率為 80% (4/5)
      When IT人員上傳檔案
      Then 系統判定為重複檔案
      And 系統顯示重複提示訊息
      And 詢問是否繼續分析

    Example: 工單ID重複率低於80%不視為重複
      Given 系統已存在檔案包含工單ID [INC001, INC002, INC003, INC004, INC005]
      And 新檔案包含工單ID [INC001, INC002, INC006, INC007, INC008]
      And 工單ID重複率為 40% (2/5)
      When IT人員上傳檔案
      Then 系統不判定為重複檔案
      And 正常進行分析

  Rule: 上傳的檔案應儲存到uploads目錄(時間戳精確到秒)
    Example: 成功上傳檔案後檢查儲存位置
      Given IT人員準備了一個檔案 "incidents.xlsx"
      And 當前時間為 "2025-10-30 14:30:00"
      When IT人員上傳檔案
      Then 檔案上傳成功
      And 檔案儲存於 "uploads/result_20251030_143000.xlsx"

    Example: 同一秒內多次上傳覆蓋前次檔案
      Given IT人員在 "2025-10-30 14:30:00" 上傳檔案 "file1.xlsx"
      And 檔案儲存為 "uploads/result_20251030_143000.xlsx"
      When IT人員在同一秒 "2025-10-30 14:30:00" 再次上傳檔案 "file2.xlsx"
      Then 新檔案覆蓋舊檔案
      And 最終儲存的是 file2.xlsx 的內容
