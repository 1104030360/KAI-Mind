# 釐清問題

Cross-Encoder重排序使用哪個模型?與Bi-Encoder的all-MiniLM-L6-v2如何協作?

# 定位

Feature：RAG對話查詢功能的Rule「檢索結果使用Cross-Encoder重排序」(line 57-69)
Example描述重排序效果,但未明確Cross-Encoder模型名稱與參數。

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 使用ms-marco-MiniLM-L-6-v2 (輕量級,速度快) |
| B | 使用ms-marco-MiniLM-L-12-v2 (較準確,稍慢) |
| C | 與Bi-Encoder一致,使用all-MiniLM-L6-v2 (簡化模型管理) |
| D | 使用Power Automate的reranking服務 |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- 影響RAG對話查詢功能的重排序實作
- 影響模型依賴與初始化流程(需載入額外模型)
- 影響重排序準確性與效能(不同模型差異)
- 影響記憶體使用(Bi-Encoder + Cross-Encoder雙模型)

# 優先級

Medium
- 影響重排序準確性與效能
- 需明確模型才能評估資源需求

---

# 釐清結果

**選擇答案**: A - 使用ms-marco-MiniLM-L-6-v2 (輕量級,速度快)

**來源**: `semantic_agent.py:44` 的CrossEncoder初始化

**更新內容**:
- `features/RAG對話查詢.feature` Line 77-93: 更新Rule標題與Example
- 明確Cross-Encoder使用ms-marco-MiniLM-L-6-v2模型
- 註明與FAISS的all-MiniLM-L6-v2雙模型協作以平衡速度與準確性

**釐清時間**: 2025-10-30
