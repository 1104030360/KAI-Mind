# 釐清問題

UploadedFile是否有處理狀態(如:uploaded, processing, completed, failed)?

# 定位

ERM: UploadedFile實體

目前欄位: id, filename, stored_filename, upload_time, file_size, file_path

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 無狀態欄位,上傳後即視為完成 |
| B | 有processing/completed/failed狀態,需新增status欄位 |
| C | 有其他狀態定義(如pending, analyzing) |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- **工單上傳功能**: 影響進度追蹤和錯誤處理邏輯
- **使用者體驗**: 若有狀態,可顯示處理進度;若無,使用者不知道檔案是否處理完成
- **資料模型擴展**: 需決定是否新增status欄位

使用情境:
- 有狀態: 上傳→processing→(分析中)→completed/failed
- 無狀態: 上傳即完成,透過session進度追蹤(/get-progress)

# 優先級

Medium

理由:
- **影響**: 影響工單上傳功能的進度追蹤設計
- **不確定性**: ERM未定義狀態,但Analysis.py有/get-progress端點暗示有進度追蹤
- **阻礙性**: 中等,影響使用者體驗設計
