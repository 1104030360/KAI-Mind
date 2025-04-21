Feature: 知識庫同步
  作為IT人員
  我想要系統自動同步知識庫資料
  以便保持Excel、SQLite、FAISS三者一致

  Note: SQLite為主要資料來源,Excel僅作為初始匯入與匯出用途

  Rule: 同步前必須備份SQLite資料庫(僅保留最近1個)
    Example: 執行同步前自動備份
      Given SQLite資料庫檔案為 "resultDB.db"
      And 當前時間為 "2025-10-30 14:30:00"
      When 系統開始同步知識庫
      Then 先刪除backup/目錄下所有舊備份
      And 建立新備份檔案 "backup/resultDB_20251030_143000.db"
      And 備份成功後才執行同步

    Example: 舊備份自動刪除
      Given backup/目錄包含舊備份 "resultDB_20251029_100000.db"
      When 系統執行新的同步備份
      Then 刪除舊備份檔案
      And 僅保留最新的備份檔案

    Note: 備份策略為僅保留最近1個備份,同步前自動刪除所有舊備份(build_kb.py:134-137)

  Rule: 使用analysisTime作為增量同步依據
    Example: 同步Excel新增的記錄到SQLite
      Given Excel檔案包含底下記錄
        | id | analysisTime |
        | INC001 | 2025-10-30T10:00:00 |
        | INC002 | 2025-10-30T11:00:00 |
      And SQLite僅包含記錄
        | id | analysisTime |
        | INC001 | 2025-10-30T10:00:00 |
      When 系統執行Excel → SQLite同步
      Then SQLite新增記錄
        | id | analysisTime |
        | INC002 | 2025-10-30T11:00:00 |

  Rule: 衝突解決策略以SQLite為準
    Example: SQLite與Excel衝突時保留SQLite
      Given Excel包含記錄
        | id | analysisTime | problem |
        | INC001 | 2025-10-30T12:00:00 | Excel版本 |
      And SQLite包含記錄
        | id | analysisTime | problem |
        | INC001 | 2025-10-30T12:00:00 | SQLite版本 |
      When 系統執行同步
      Then SQLite的記錄保持為
        | id | analysisTime | problem |
        | INC001 | 2025-10-30T12:00:00 | SQLite版本 |
      And Excel資料被忽略

    Example: SQLite不存在的記錄才從Excel新增
      Given Excel包含記錄
        | id | analysisTime | problem |
        | INC002 | 2025-10-30T11:00:00 | 新工單 |
      And SQLite不包含 INC002
      When 系統執行Excel → SQLite同步
      Then SQLite新增記錄
        | id | analysisTime | problem |
        | INC002 | 2025-10-30T11:00:00 | 新工單 |

  Rule: SQLite更新後完整重建FAISS索引
    Example: SQLite新增記錄後完整重建FAISS
      Given SQLite原有 100 筆記錄
      And SQLite新增了 5 筆記錄
      And 現在SQLite共有 105 筆記錄
      When 系統執行SQLite → FAISS同步
      Then 讀取所有 105 筆記錄
      And 生成 105 個384維向量(使用paraphrase-MiniLM-L6-v2模型)
      And 使用SHA-256 hash映射ID
      And 完整重建FAISS索引檔案 "kb_index.faiss"
      And 更新元資料檔案 "kb_metadata.json"
      And 更新文本語料檔案 "kb_texts.pkl"

    Example: 完整重建而非增量更新
      Given FAISS索引已存在
      When 執行同步
      Then 刪除舊索引
      And 從SQLite重新讀取所有資料
      And 重新生成所有向量
      And 建立全新的FAISS索引

  Rule: ID映射使用SHA-256 hash mod 2^63
    Example: 字串ID轉換為int64
      Given 工單ID為 "INC40125246"
      When 系統映射ID到int64
      Then 計算SHA-256 hash
      And 對 2^63 取模
      And 得到int64 ID

  Rule: 防止並發建構知識庫
    Example: 建構中時拒絕新的建構請求
      Given 知識庫正在建構中
      And 鎖定檔案 "kb_building.lock" 存在
      When IT人員觸發知識庫建構
      Then 操作失敗
      And 系統顯示訊息 "知識庫建構中,請稍候"

    Example: 建構完成後刪除鎖定檔
      Given 知識庫建構完成
      When 系統完成同步流程
      Then 刪除鎖定檔案 "kb_building.lock"
