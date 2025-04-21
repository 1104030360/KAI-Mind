# KAI Mind - 技術文檔中心

歡迎來到 KAI Mind 的技術文檔中心。本目錄包含系統的完整技術文檔，涵蓋系統架構、流程設計、需求規格、程式碼改進計畫等各個面向。

---

## 📚 文檔導覽

```
docs/
├── README.md                   # 本檔案 - 文檔總覽與導航
├── flow/                       # 系統架構與流程圖
│   ├── 1-system-architecture.md
│   ├── 2-upload-flow.md
│   ├── 3-clustering-flow.md
│   ├── 4-rag-chat-flow.md
│   ├── 5-class-diagram.md
│   └── README.md
├── improve/                    # 程式碼改進計畫
│   ├── completed/              # 已完成的改進
│   ├── todo/                   # 待執行的改進
│   ├── prompts/                # AI 助手提示詞
│   └── README.md
└── spec/                       # 需求規格與模型
    ├── draft/                  # 需求草稿
    ├── features/               # Gherkin 功能規格
    ├── .clarify/               # 規格澄清問題
    ├── prompts/                # 規格生成提示詞
    ├── erm.dbml                # 資料模型
    └── README.md
```

---

## 🎯 快速開始

### 我是新手開發者
👉 **建議閱讀順序**：
1. 📖 [專案說明](../CLAUDE.md) - 了解專案概述、技術棧、常用指令
2. 🏗️ [系統架構](./flow/1-system-architecture.md) - 理解整體架構
3. 📊 [上傳流程](./flow/2-upload-flow.md) - 了解核心業務流程
4. 🤖 [RAG 對話流程](./flow/4-rag-chat-flow.md) - 理解 AI 對話機制
5. 👥 [Agent 架構](../agents/README.md) - 熟悉多 Agent 系統

### 我要修改功能
👉 **建議閱讀順序**：
1. 📋 [需求規格](./spec/README.md) - 查看功能需求定義
2. 🔄 [相關流程圖](./flow/README.md) - 理解業務邏輯
3. 🔧 [改進計畫](./improve/README.md) - 查看現有改進計畫
4. 📝 開始開發前先閱讀 [CLAUDE.md](../CLAUDE.md) 的開發指南

### 我要規劃新功能
👉 **建議閱讀順序**：
1. 📐 [需求規格模型](./spec/README.md) - 了解現有規格結構
2. 🤔 [澄清問題範例](./spec/.clarify/) - 參考規格問題的處理方式
3. 📝 [規格生成提示詞](./spec/prompts/README.md) - 使用標準化流程
4. 🏗️ [系統架構](./flow/1-system-architecture.md) - 確認擴展點

### 我要優化程式碼
👉 **建議閱讀順序**：
1. 🔧 [改進計畫總覽](./improve/README.md) - 查看四階段改進計畫
2. ✅ [已完成改進](./improve/completed/) - 參考過往經驗
3. 📋 [程式碼審查報告](./improve/todo/code_review_improvements.md) - 了解已知問題
4. 🎯 選擇合適階段執行

---

## 📂 各目錄詳細說明

### 1. 📊 `/flow` - 系統架構與流程圖

**目的**: 以圖表和流程說明的方式，描述系統的設計與運作機制。

| 文件 | 內容 | 適合讀者 |
|------|------|---------|
| [1-system-architecture.md](./flow/1-system-architecture.md) | 整體系統架構、組件關係、技術堆疊 | 所有開發者 |
| [2-upload-flow.md](./flow/2-upload-flow.md) | Excel 上傳、AI 分析、風險評分流程 | 後端開發者 |
| [3-clustering-flow.md](./flow/3-clustering-flow.md) | 事件聚類、報表生成、雲端同步 | ML/AI 開發者 |
| [4-rag-chat-flow.md](./flow/4-rag-chat-flow.md) | RAG 對話、Agent 協調、知識庫檢索 | AI 系統開發者 |
| [5-class-diagram.md](./flow/5-class-diagram.md) | 類別結構、物件關係、程式碼架構 | 架構師/開發者 |

**何時閱讀**：
- ✅ 加入專案初期，建立整體認知
- ✅ 修改核心流程前，理解影響範圍
- ✅ 進行架構重構時，參考現有設計
- ✅ 編寫技術文檔時，引用標準流程

---

### 2. 🔧 `/improve` - 程式碼改進計畫

**目的**: 系統化管理程式碼品質改進工作，按風險等級分階段執行。

#### 📁 子目錄結構

**`completed/`** - 已完成的改進
- ✅ `phase1_safe_improvements.md` - 第一階段安全改進（零風險）
- ✅ `phase1_discovered_issues.md` - 執行中發現的問題

**`todo/`** - 待執行的改進
- 🟡 `phase2_lowrisk_improvements.md` - 第二階段低風險改進
- 🟠 `phase3_careful_improvements.md` - 第三階段謹慎改進
- 🔴 `phase4_do_not_touch.md` - 第四階段核心重構（暫不執行）
- 📋 `code_review_improvements.md` - 完整程式碼審查報告

**`prompts/`** - AI 助手提示詞
- 用於生成改進計畫的標準化提示詞範本

#### 🎯 四階段改進策略

| 階段 | 風險 | 狀態 | 時間 | 影響 |
|------|------|------|------|------|
| Phase 1 | 🟢 極低 | ✅ 完成 | 2.5h | 可讀性改善 |
| Phase 2 | 🟡 低 | ⏸️ 待執行 | 1-2天 | 性能與維護性 |
| Phase 3 | 🟠 中 | 📋 待評估 | 2-3天 | 部分邏輯變更 |
| Phase 4 | 🔴 高 | 🚫 暫不執行 | 數週 | 核心重構 |

**詳細資訊**: 參見 [improve/README.md](./improve/README.md)

**何時閱讀**：
- ✅ 計畫進行程式碼重構時
- ✅ 發現程式碼品質問題時
- ✅ 需要系統化改進策略時
- ✅ 參考過往改進經驗時

**執行記錄**: 詳細的執行過程記錄在 [`/schedule-mustupdate/`](../schedule-mustupdate/) 目錄

---

### 3. 📐 `/spec` - 需求規格與模型

**目的**: 提供結構化的需求規格文檔，支援從需求到實作的完整追溯。

#### 📁 子目錄結構

**`draft/`** - 需求草稿
- 📄 `demand.md` - 原始需求文件（中文描述）

**`features/`** - Gherkin 格式功能規格
- 📝 使用 BDD (Behaviour-Driven Development) 語法
- 包含 9 個核心功能的詳細規格：
  - 工單上傳、問題摘要提取、解決方案提取
  - 風險評分、工單聚類、知識庫同步
  - RAG 對話查詢、對話會話管理、系統配置管理

**`.clarify/`** - 規格澄清與疑問
- `data/` - 資料模型相關問題（14 個）
- `features/` - 功能需求相關問題（29 個）
- `resolved/` - 已解決的問題

**`prompts/`** - 規格生成工作流程
- 📖 6 階段標準化流程（Formulation → Discovery → Clarify → Design → Test → Implement）
- 📚 `formulation-rules.md` - 規格制定規則

**核心檔案**:
- 🗄️ `erm.dbml` - DBML 格式的資料實體關係模型

#### 🔄 規格開發流程

```
原始需求 (demand.md)
    ↓
需求分析 (prompts/1.formulation.md)
    ↓
規格模型化 (erm.dbml + features/*.feature)
    ↓
澄清疑問 (.clarify/)
    ↓
設計與實作 (prompts/4-6)
```

**詳細資訊**: 參見 [spec/README.md](./spec/README.md)

**何時閱讀**：
- ✅ 開發新功能前，查看需求定義
- ✅ 遇到需求不明確時，參考 `.clarify/`
- ✅ 設計資料庫架構時，查看 `erm.dbml`
- ✅ 編寫測試案例時，參考 Gherkin 規格
- ✅ 規劃新專案時，使用標準化 `prompts/` 流程

---

## 🔗 相關文檔連結

### 專案核心文檔

| 文件 | 位置 | 用途 |
|------|------|------|
| **CLAUDE.md** | [`/CLAUDE.md`](../CLAUDE.md) | 專案主文檔，AI 助手參考指南 |
| **README.md** | [`/README.md`](../README.md) | 專案說明與使用指南 |
| **AGENTS.md** | [`/AGENTS.md`](../AGENTS.md) | 多 Agent 系統說明 |
| **GEMINI.md** | [`/GEMINI.md`](../GEMINI.md) | Gemini AI 整合說明 |

### Agent 系統文檔

| 文件 | 位置 | 用途 |
|------|------|------|
| **agents/README.md** | [`/agents/README.md`](../agents/README.md) | 多 Agent 架構與互動流程 |
| **semantic_agent.py** | [`/agents/semantic_agent.py`](../agents/semantic_agent.py) | 語義搜尋代理 |
| **sql_agent.py** | [`/agents/sql_agent.py`](../agents/sql_agent.py) | SQL 查詢代理 |
| **hybridquery_agent.py** | [`/agents/hybridquery_agent.py`](../agents/hybridquery_agent.py) | 混合查詢代理 |

### 執行記錄與進度追蹤

| 目錄 | 位置 | 用途 |
|------|------|------|
| **schedule-mustupdate/** | [`/schedule-mustupdate/`](../schedule-mustupdate/) | Phase 1 改進的詳細執行記錄 |

---

## 📖 文檔使用指南

### 如何查找資訊

#### 按角色查找

**產品經理 / 需求分析師**:
1. 📐 [`spec/draft/demand.md`](./spec/draft/demand.md) - 原始需求
2. 📊 [`spec/features/`](./spec/features/) - 結構化功能規格
3. 🤔 [`spec/.clarify/`](./spec/.clarify/) - 需求澄清記錄

**系統架構師**:
1. 🏗️ [`flow/1-system-architecture.md`](./flow/1-system-architecture.md) - 系統架構
2. 🗄️ [`spec/erm.dbml`](./spec/erm.dbml) - 資料模型
3. 👥 [`agents/README.md`](../agents/README.md) - Agent 架構

**後端開發者**:
1. 📖 [`CLAUDE.md`](../CLAUDE.md) - 開發指南
2. 🔄 [`flow/2-upload-flow.md`](./flow/2-upload-flow.md) - 業務流程
3. 🔧 [`improve/README.md`](./improve/README.md) - 改進計畫

**AI/ML 工程師**:
1. 🤖 [`flow/4-rag-chat-flow.md`](./flow/4-rag-chat-flow.md) - RAG 流程
2. 👥 [`agents/README.md`](../agents/README.md) - Agent 系統
3. 📊 [`flow/3-clustering-flow.md`](./flow/3-clustering-flow.md) - 聚類流程

**QA 測試人員**:
1. 📝 [`spec/features/`](./spec/features/) - Gherkin 測試規格
2. 🔄 [`flow/`](./flow/) - 功能流程圖
3. 📋 [`improve/todo/code_review_improvements.md`](./improve/todo/code_review_improvements.md) - 已知問題

#### 按任務查找

| 任務 | 文檔路徑 |
|------|---------|
| 了解系統架構 | [`flow/1-system-architecture.md`](./flow/1-system-architecture.md) |
| 修改上傳功能 | [`flow/2-upload-flow.md`](./flow/2-upload-flow.md) + [`spec/features/工單上傳.feature`](./spec/features/) |
| 優化聚類演算法 | [`flow/3-clustering-flow.md`](./flow/3-clustering-flow.md) |
| 修改 RAG 對話 | [`flow/4-rag-chat-flow.md`](./flow/4-rag-chat-flow.md) + [`agents/README.md`](../agents/README.md) |
| 設計資料庫 | [`spec/erm.dbml`](./spec/erm.dbml) |
| 重構程式碼 | [`improve/README.md`](./improve/README.md) |
| 編寫測試案例 | [`spec/features/`](./spec/features/) |
| 釐清需求 | [`spec/.clarify/`](./spec/.clarify/) |

---

## 🔄 文檔維護

### 文檔更新原則

1. **同步更新**: 程式碼變更時，必須同步更新相關文檔
2. **版本記錄**: 重大變更應記錄在文件開頭
3. **交叉引用**: 使用相對路徑連結相關文檔
4. **保持簡潔**: 避免重複內容，善用引用連結

### 文檔貢獻指南

#### 新增文檔

1. **選擇合適目錄**:
   - 架構/流程 → `flow/`
   - 需求/規格 → `spec/`
   - 改進計畫 → `improve/`

2. **使用標準格式**:
   - Markdown 格式
   - 清晰的標題層級
   - 必要的程式碼範例
   - 適當的圖表說明

3. **更新索引**: 在對應的 README.md 中添加連結

#### 修改現有文檔

1. **檢查影響範圍**: 確認是否有其他文檔引用
2. **保持一致性**: 術語、格式、風格統一
3. **記錄變更**: 在文件開頭添加更新日期與摘要
4. **通知相關人員**: 重大變更需通知團隊

### 文檔品質檢查

- [ ] Markdown 語法正確
- [ ] 所有連結有效
- [ ] 程式碼範例可執行
- [ ] 圖表清晰易懂
- [ ] 無拼寫錯誤
- [ ] 術語使用一致

---

## 🛠️ 工具與資源

### 推薦工具

| 工具 | 用途 | 連結 |
|------|------|------|
| **Typora** | Markdown 編輯器 | https://typora.io/ |
| **Draw.io** | 流程圖繪製 | https://app.diagrams.net/ |
| **dbdiagram.io** | ER 圖視覺化 | https://dbdiagram.io/ |
| **Gherkin Editor** | BDD 規格編輯 | VS Code Extension |

### 文檔規範

- **Markdown 風格**: 遵循 [CommonMark](https://commonmark.org/) 規範
- **DBML 語法**: 參考 [DBML 文檔](https://www.dbml.org/docs/)
- **Gherkin 語法**: 參考 [Cucumber 文檔](https://cucumber.io/docs/gherkin/)
- **Mermaid 圖表**: 參考 [Mermaid 文檔](https://mermaid-js.github.io/)

---

## 📊 文檔統計

### 文檔數量

| 類別 | 數量 | 說明 |
|------|------|------|
| 架構流程 | 5 個 | `flow/` 目錄 |
| 改進計畫 | 5 個 | `improve/` 目錄（不含子目錄） |
| 需求規格 | 9 個 | `spec/features/` Gherkin 檔案 |
| 澄清問題 | 43 個 | `spec/.clarify/` 子目錄 |
| 提示詞範本 | 13 個 | `spec/prompts/` + `improve/prompts/` |
| **總計** | **75+** | 不含此 README |

### 文檔覆蓋率

- ✅ 系統架構: 100%
- ✅ 核心流程: 100% (上傳、聚類、RAG、同步)
- ✅ 資料模型: 100%
- ✅ 功能規格: 100% (9 個核心功能)
- ⚠️ API 文檔: 待補充
- ⚠️ 部署文檔: 待補充

---

## 🤝 支援與反饋

### 遇到問題？

1. 📖 **先查看文檔**: 檢查對應目錄的 README
2. 🔍 **搜尋關鍵字**: 使用 `grep` 或 IDE 搜尋功能
3. 📋 **查看 Issues**: 檢查 `spec/.clarify/` 是否有類似問題
4. 💬 **詢問團隊**: 在團隊頻道提問

### 文檔改進建議

如果您發現文檔有以下問題，請提出改進建議：
- ❌ 資訊過時或不正確
- ❌ 連結失效
- ❌ 說明不清楚
- ❌ 缺少重要資訊
- ❌ 格式錯誤

---

## 📝 版本歷史

| 版本 | 日期 | 變更摘要 | 作者 |
|------|------|---------|------|
| 1.0.0 | 2025-10-30 | 建立文檔中心主 README，整合所有子目錄 | Claude Code |

---

**最後更新**: 2025-10-30
**維護者**: Development Team
**版本**: 1.0.0

---

## 🚀 下一步

根據您的角色和目標，建議您：

1. **新手開發者** → 閱讀 [`CLAUDE.md`](../CLAUDE.md) 和 [`flow/1-system-architecture.md`](./flow/1-system-architecture.md)
2. **開始開發** → 查看 [`spec/features/`](./spec/features/) 的功能規格
3. **程式碼重構** → 參考 [`improve/README.md`](./improve/README.md) 的改進計畫
4. **需求分析** → 研讀 [`spec/README.md`](./spec/README.md) 的規格模型

祝您開發順利！ 🎉
