# Static JavaScript - 前端腳本庫

本目錄包含 KAI Mind 的**客戶端 JavaScript 代碼**，負責所有前端互動、AJAX 通訊、UI 動畫與狀態管理。

---

## 📁 目錄結構

```
static/js/
├── README.md              # 本檔案 - JavaScript 模組說明
├── FrontEnd.js            # 主要前端邏輯（43 KB，上傳與進度管理）
├── chat_ui.js             # RAG 聊天界面（16 KB）
├── cluster_trigger.js     # 聚類觸發與結果管理（16 KB）
├── system_settings.js     # 系統設定統一管理（19 KB）⭐ NEW (2025-11-22)
├── history.js             # 歷史記錄分頁展示（8.7 KB）
├── manual_input.js        # 手動輸入管理（8.3 KB）
└── result.js              # 分析結果展示（18 KB）
```

**總計**: 7 個檔案，~130 KB

> ⚠️ **DEPRECATED** (2025-11-22): `gpt_prompt.js` 已被移除，功能已整合至 `system_settings.js`

---

## 📚 文件詳細說明

### 1. `FrontEnd.js` - 主要前端邏輯 ⭐ 核心模組

**檔案大小**: 43 KB
**功能**: 首頁文件上傳、進度追蹤、歷史記錄管理

#### 主要功能

##### 📤 文件上傳
- **拖曳上傳**: 支援拖曳 Excel 檔案到指定區域
- **檔案預覽**: 上傳前可預覽 Excel 內容
- **格式驗證**: 僅接受 `.xlsx` 格式
- **大小限制**: 10 MB 上限

**核心變數**:
```javascript
const dropArea = document.getElementById('dropArea');
const previewTableWrapper = document.getElementById('previewTableWrapper');
let droppedFile = null;  // 暫存拖曳上傳的檔案
```

**關鍵功能**:
```javascript
// 拖曳上傳事件處理
dropArea.addEventListener('drop', handleFileDrop);
dropArea.addEventListener('dragover', preventDefaults);
```

##### ⏳ 進度追蹤（輪詢機制）

**輪詢間隔**: 700ms
**API 端點**: `/get-progress`

```javascript
function startProgressPolling() {
  progressPolling = setInterval(() => {
    fetch('/get-progress')
      .then(res => res.json())
      .then(data => {
        // 解析日誌並顯示
        const logs = data.progress.split('\n');
        for (let i = lastLogCount; i < logs.length; i++) {
          appendLogMessage(logs[i]);
        }
      });
  }, 700);
}
```

**進度 Modal**:
- 顯示即時處理日誌
- 自動滾動到底部
- 完成後自動停止輪詢

##### 📊 歷史記錄管理

**時間範圍**: 30 天
```javascript
const HISTORY_MINUTES_LIMIT = 60 * 24 * 30;  // 30 天
```

**功能**:
- 顯示最近分析記錄
- 點擊查看詳細結果
- 支援刪除與重新分析

##### 🌓 UI 狀態管理

- **深色模式**: localStorage 持久化
- **側邊欄折疊**: 響應式布局
- **Bootstrap Modal**: 管理多個彈窗實例

```javascript
const logModal = new bootstrap.Modal(
  document.getElementById('logModal'),
  { backdrop: 'static' }
);
```

#### 依賴項

**外部庫**:
- Bootstrap 5 (Modal, Toast)
- jQuery (AJAX, DOM 操作)

**API 端點**:
- `POST /upload` - 文件上傳
- `GET /get-progress` - 進度查詢
- `GET /history-list` - 歷史記錄

---

### 2. `chat_ui.js` - RAG 聊天界面

**檔案大小**: 16 KB
**功能**: 知識庫查詢聊天介面

#### 主要功能

##### 💬 訊息渲染

**支援格式**:
- Markdown 代碼塊（`code`）
- 多行代碼（` ```...``` `）
- 換行處理（`\n` → `<br>`）
- HTML 圖片標籤

```javascript
function renderMessage(content) {
  // 處理代碼塊
  let parts = content.split(/```([^`]+)```/gs);
  for (let i = 0; i < parts.length; i++) {
    if (i % 2 === 0) {
      // 非代碼塊
      parts[i] = parts[i]
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\n/g, "<br>");
    } else {
      // 代碼塊
      parts[i] = `<pre><code>${parts[i]}</code></pre>`;
    }
  }
  return parts.join("");
}
```

##### 💾 對話歷史

**存儲方式**: localStorage
```javascript
let chatHistory = JSON.parse(
  localStorage.getItem("chatHistory") || "[]"
);
```

**功能**:
- 持久化對話記錄
- 頁面刷新後保留
- 支援清空歷史

##### ⌨️ 輸入處理

**快捷鍵**:
- `Enter`: 發送訊息
- `Shift + Enter`: 換行

```javascript
chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    document.getElementById("chatForm").requestSubmit();
  }
});
```

##### 📜 自動滾動

```javascript
function scrollToBottom() {
  const box = document.getElementById("chatBox");
  box.scrollTo({
    top: box.scrollHeight,
    behavior: "smooth"
  });
}
```

#### 使用場景

1. **用戶發送查詢** → AJAX POST 到 `/chat` → 顯示 AI 回應
2. **渲染 Markdown** → 支援代碼高亮與格式化
3. **保存對話** → localStorage 持久化
4. **響應式 UI** → 自動滾動到最新訊息

#### API 端點

- `POST /chat` - 發送 RAG 查詢
- `GET /chat-history` - 獲取歷史對話

---

### 3. `cluster_trigger.js` - 聚類觸發與結果管理

**檔案大小**: 16 KB
**功能**: 聚類分析觸發、結果分頁加載

#### 主要功能

##### 📂 分批載入機制

**Summary 文件**:
```javascript
let summaryOffset = 0;
const summaryLimit = 20;  // 每次載入 20 筆
```

**Clustered 文件**:
```javascript
let clusteredOffset = 0;
const clusteredLimit = 20;
```

**載入流程**:
```javascript
async function loadSummaryFilesBatch() {
  if (isLoadingSummary) return;  // 防止重複請求
  isLoadingSummary = true;

  const res = await fetch(
    `/list-summaries?offset=${summaryOffset}&limit=${summaryLimit}`
  );
  const files = await res.json();

  files.forEach(file => appendFileCard(file));
  summaryOffset += summaryLimit;
  isLoadingSummary = false;
}
```

##### 🎯 聚類進度 Modal

**自訂背景遮罩**:
```javascript
function showCustomBackdrop() {
  document.getElementById("customBackdrop")
    .classList.add("active");
}
```

**進度 Modal**:
```javascript
function openProgressModal() {
  showCustomBackdrop();
  const modal = new bootstrap.Modal(
    document.getElementById('clusterProgressModal'),
    { backdrop: false }
  );
  modal.show();
}
```

##### 🔄 重新載入結果

```javascript
async function reloadSummaryAndClusteredLists() {
  // 重置偏移量
  summaryOffset = 0;
  clusteredOffset = 0;

  // 清空列表
  document.getElementById('summaryFileList').innerHTML = '';
  document.getElementById('clusteredFileList').innerHTML = '';

  // 重新載入
  await loadSummaryFilesBatch();
  await loadClusteredFilesBatch();
}
```

##### 📥 無限滾動 / 載入更多

**觸發方式**:
- 點擊「載入更多」按鈕
- 或使用滾動監聽（可選）

**防止重複載入**:
```javascript
if (isLoadingSummary) return;  // 標誌位鎖定
```

#### 使用場景

1. **觸發聚類** → POST `/cluster` → 顯示進度 Modal
2. **分批載入結果** → GET `/list-summaries?offset=0&limit=20`
3. **點擊卡片** → 下載或預覽 Excel 文件
4. **重新載入** → 清空並重新獲取最新結果

#### API 端點

- `POST /cluster` - 觸發聚類分析
- `GET /list-summaries` - 獲取 Summary 文件列表（分頁）
- `GET /list-clustered` - 獲取 Clustered 文件列表（分頁）
- `GET /download-summary/:filename` - 下載文件

---

### 4. `system_settings.js` - 系統設定統一管理 ⭐ NEW

**檔案大小**: 19 KB
**功能**: 整合所有系統配置的統一管理介面（取代舊的 gpt_prompt.js）

#### 主要功能

##### 📊 Tab 1: 總體權重配置

**功能**: 管理風險評分的主要權重（severity vs frequency）

**API 呼叫**:
```javascript
// 載入當前權重
const response = await fetch('/api/v2/config/weight');
const data = await response.json();
// data.severityWeight + data.frequencyWeight = 1.0

// 儲存新權重
await fetch('/api/v2/config/weight', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    severityWeight: 0.6,
    frequencyWeight: 0.4
  })
});
```

**互動元素**:
- 兩個聯動的滑桿（Range Slider）
- 自動計算確保總和為 1.0
- 即時顯示百分比

##### ⚖️ Tab 2: 風險權重配置

**功能**: 管理 6 個細部風險評分權重

**權重項目**:
```javascript
{
  "severity": {
    "keyword": 5.0,      // 高風險關鍵字
    "multi_user": 3.0,   // 多用戶影響
    "escalation": 2.0    // 升級事件
  },
  "frequency": {
    "config_item": 5.0,      // 配置項目
    "role_component": 3.0,   // 角色組件
    "time_cluster": 2.0      // 時間聚類
  }
}
```

**API 呼叫**:
```javascript
// 載入風險權重
const response = await fetch('/api/v2/config/risk-weights');
const weights = await response.json();

// 儲存修改
await fetch('/api/v2/config/risk-weights', {
  method: 'POST',
  body: JSON.stringify(weights)
});
```

##### 📝 Tab 3: 風險語句管理

**功能**: CRUD 操作風險關鍵字句子

**三種類別**:
- `high_risk` - 高風險語句（火災、觸電等）
- `escalate` - 需升級語句（緊急、嚴重等）
- `multi_user` - 多用戶影響語句（全體、所有人等）

**API 呼叫**:
```javascript
// 載入語句列表
const response = await fetch(`/api/v2/config/risk-sentences?category=high_risk`);
const data = await response.json();
const sentences = data.sentences || [];

// 新增語句
await fetch('/api/v2/config/risk-sentences', {
  method: 'POST',
  body: JSON.stringify({ category: 'high_risk', sentence: '火災' })
});

// 編輯語句
await fetch('/api/v2/config/risk-sentences', {
  method: 'PUT',
  body: JSON.stringify({ category: 'high_risk', old_sentence: '火災', new_sentence: '火警' })
});

// 刪除語句
await fetch('/api/v2/config/risk-sentences', {
  method: 'DELETE',
  body: JSON.stringify({ category: 'high_risk', sentence: '火災' })
});
```

##### 🤖 Tab 4: AI 模型配置

**功能**: 管理 GPT Prompt 模板與模型映射

**Prompt 類型**:
- `solution` - 解決方案生成
- `summary` - 問題摘要生成
- `cluster` - 聚類命名

**API 呼叫**:
```javascript
// 載入所有 Prompt
const response = await fetch('/api/v2/gpt-prompts');
const data = await response.json();
const prompts = data.prompts || [];

// 載入 Prompt 映射
const mappingResponse = await fetch('/api/v2/gpt-prompt-map');
const mapping = await mappingResponse.json();
// mapping = { solution: { prompt: 'default', model: 'gpt-4' }, ... }

// 新增 Prompt
await fetch('/api/v2/gpt-prompts', {
  method: 'POST',
  body: JSON.stringify({ prompt_name: 'custom', prompt_text: '...' })
});

// 更新映射
await fetch('/api/v2/gpt-prompt-map', {
  method: 'POST',
  body: JSON.stringify({
    solution: { prompt: 'custom', model: 'gpt-4' }
  })
});
```

#### 使用場景

1. **調整風險評分策略** → Tab 1 修改總體權重 → 儲存
2. **精細調整風險權重** → Tab 2 修改 6 個細部權重 → 儲存
3. **管理高風險關鍵字** → Tab 3 新增/編輯/刪除語句
4. **自訂 AI 分析 Prompt** → Tab 4 建立新 Prompt → 更新映射

#### API 端點

**配置管理**:
- `GET/POST /api/v2/config/weight` - 總體權重
- `GET/POST /api/v2/config/risk-weights` - 風險權重

**風險語句**:
- `GET /api/v2/config/risk-sentences?category=xxx` - 查詢語句
- `POST /api/v2/config/risk-sentences` - 新增語句
- `PUT /api/v2/config/risk-sentences` - 編輯語句
- `DELETE /api/v2/config/risk-sentences` - 刪除語句

**Prompt 管理**:
- `GET /api/v2/gpt-prompts` - 獲取所有 Prompt
- `POST /api/v2/gpt-prompts` - 新增 Prompt
- `DELETE /api/v2/gpt-prompts` - 刪除 Prompt
- `GET/POST /api/v2/gpt-prompt-map` - Prompt 映射配置

---

### 5. `history.js` - 歷史記錄分頁展示

**檔案大小**: 8.7 KB
**功能**: 分頁顯示歷史分析記錄

#### 主要功能

##### 📄 分頁機制

**分頁配置**:
```javascript
let currentPage = 1;
let pageSize = 3;        // 每頁 3 筆（配合卡片排版）
let totalPages = 1;
```

**載入頁面**:
```javascript
async function loadHistoryPage(page) {
  const res = await fetch(
    `/history-list?page=${page}&pageSize=${pageSize}`
  );
  const data = await res.json();

  totalPages = Math.ceil(data.total / pageSize);
  currentPage = page;

  renderHistoryCards(data.records);
  updatePagination();
}
```

##### 🃏 卡片渲染

**Bootstrap 卡片佈局**:
```html
<div class="col-12 col-sm-6 col-md-4">
  <div class="history-item card p-3 h-100 shadow-sm">
    <h5>${item.file}</h5>
    <small>${item.time}</small>
    <p>${item.summary}</p>
    <div class="btn-group">
      <a href="/get-json?file=${item.uid}.json">預覽 JSON</a>
      <a href="/get-excel?file=${item.uid}.xlsx">下載 Excel</a>
    </div>
  </div>
</div>
```

**響應式設計**:
- 手機: 1 列（col-12）
- 平板: 2 列（col-sm-6）
- 桌面: 3 列（col-md-4）

##### 🔍 無記錄處理

```javascript
const noHistoryMsg = document.getElementById('no-history-msg');
noHistoryMsg.style.display =
  (savedHistory.length === 0) ? 'block' : 'none';
```

##### 🔄 分頁導航

**功能**:
- 上一頁 / 下一頁按鈕
- 頁碼顯示（1 / 5）
- 禁用邊界按鈕（第一頁/最後一頁）

#### 使用場景

1. **進入歷史頁** → 自動載入第 1 頁
2. **點擊下一頁** → `loadHistoryPage(currentPage + 1)`
3. **預覽結果** → 點擊卡片查看詳細 JSON
4. **下載 Excel** → 直接下載原始檔案

#### API 端點

- `GET /history-list?page=1&pageSize=3` - 分頁查詢
- `GET /get-json?file=xxx.json` - 獲取 JSON
- `GET /get-excel?file=xxx.xlsx` - 下載 Excel

---

### 6. `manual_input.js` - 手動輸入管理

**檔案大小**: 8.3 KB
**功能**: 手動新增訓練句子與標籤管理

#### 主要功能

##### ✍️ 句子輸入表單

**表單元素**:
```javascript
const form = document.getElementById("sentenceForm");
const textInput = document.getElementById("sentenceText");
const tagInput = document.getElementById("sentenceTag");
```

**提交處理**:
```javascript
form.addEventListener('submit', async (e) => {
  e.preventDefault();

  const sentence = textInput.value.trim();
  const tag = tagInput.value.trim();

  // POST 到後端
  await fetch('/add-sentence', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sentence, tag })
  });

  // 清空表單並重新載入列表
  textInput.value = '';
  tagInput.value = '';
  loadSentences();
});
```

##### 📝 句子列表渲染

**本地快取**:
```javascript
let sentenceCache = JSON.parse(
  localStorage.getItem("sentenceCache") || "[]"
);
```

**渲染函數**:
```javascript
function renderSentences(sentences) {
  const listContainer = document.getElementById("existingSentences");
  listContainer.innerHTML = '';

  sentences.forEach(item => {
    const div = document.createElement('div');
    div.className = 'sentence-item';
    div.innerHTML = `
      <span class="tag">${item.tag}</span>
      <span class="text">${item.sentence}</span>
      <button onclick="editSentence(${item.id})">編輯</button>
      <button onclick="deleteSentence(${item.id})">刪除</button>
    `;
    listContainer.appendChild(div);
  });
}
```

##### ✏️ 編輯與刪除

**編輯功能**:
```javascript
const saveEditBtn = document.getElementById('saveEditBtn');

function editSentence(id) {
  // 填充表單
  // 顯示「儲存編輯」按鈕
  // 隱藏「新增」按鈕
}

saveEditBtn.addEventListener('click', async () => {
  // PUT /update-sentence/:id
  // 重新載入列表
});
```

**刪除功能**:
```javascript
async function deleteSentence(id) {
  if (!confirm('確定要刪除？')) return;

  await fetch(`/delete-sentence/${id}`, {
    method: 'DELETE'
  });

  loadSentences();
}
```

##### 🎨 深色模式

**與全站同步**:
```javascript
const toggleBtn = document.getElementById("toggleDarkMode");
const isDark = localStorage.getItem("dark-mode") === "true";

document.body.classList.toggle("dark-mode", isDark);
toggleBtn.innerHTML = isDark ? "🌞 淺色模式" : "🌙 深色模式";
```

##### 📂 Accordion 折疊

**展開/關閉控制**:
```javascript
const collapse = document.getElementById('collapseSentences');
const btn = document.getElementById('toggleAccordionBtn');

collapse.addEventListener('show.bs.collapse', () => {
  btn.innerText = '點擊關閉';
});

collapse.addEventListener('hide.bs.collapse', () => {
  btn.innerText = '點擊展開';
});
```

#### 使用場景

1. **新增訓練句子** → 填寫表單 → POST `/add-sentence`
2. **查看現有句子** → 展開 Accordion → 顯示列表
3. **編輯句子** → 點擊編輯 → 修改後 PUT `/update-sentence`
4. **刪除句子** → 點擊刪除 → 確認後 DELETE

#### API 端點

- `POST /add-sentence` - 新增句子
- `GET /get-sentences` - 獲取所有句子
- `PUT /update-sentence/:id` - 更新句子
- `DELETE /delete-sentence/:id` - 刪除句子

---

### 7. `result.js` - 分析結果展示

**檔案大小**: 18 KB
**功能**: 分批載入與渲染分析結果卡片

#### 主要功能

##### 📦 分批載入機制

**配置**:
```javascript
let currentStart = 0;
const limit = 20;        // 每次載入 20 筆
let allLoaded = false;
```

**載入函數**:
```javascript
async function loadNextBatch(weights, filterStartDate) {
  if (allLoaded) return;

  const loadMoreBtn = document.getElementById('loadMoreBtn');
  loadMoreBtn.disabled = true;
  loadMoreBtn.innerText = '載入中...';

  let rangeDays = localStorage.getItem('filter-days') || '0';

  const res = await fetch(
    `/get-results?start=${currentStart}&limit=${limit}&days=${rangeDays}`
  );
  const data = await res.json();

  if (data.length === 0) {
    allLoaded = true;
    loadMoreBtn.innerText = '已載入全部資料';
    return;
  }

  data.forEach(row => renderCard(row, weights, filterStartDate));
  currentStart += limit;

  loadMoreBtn.disabled = false;
  loadMoreBtn.innerText = '載入更多';
}
```

##### 🎴 卡片渲染

**風險等級樣式**:
```javascript
function riskLevelToClass(level) {
  switch(level) {
    case '高風險': return 'risk-critical';
    case '中風險': return 'risk-high';
    case '低風險': return 'risk-medium';
    case '忽略': default: return 'risk-low';
  }
}
```

**卡片內容**:
- Case ID
- 風險等級（顏色標記）
- 問題摘要
- AI 建議解決方案
- 權重分數
- 相關圖表

##### 📊 圖表渲染

**整合可視化**:
```javascript
Promise.resolve().then(() => {
  if (typeof window.renderAllCharts === 'function') {
    window.renderAllCharts();  // 來自 resultViz.js
  }
});
```

##### 📈 進度條動畫

**動畫效果**:
```javascript
document.querySelectorAll('.progress-wrapper').forEach(wrapper => {
  const bar = wrapper.querySelector('.progress-bar');
  const percentLabel = wrapper.querySelector('.progress-percent');

  const value = parseFloat(bar.getAttribute('value')) || 0;
  const maxValue = parseFloat(bar.getAttribute('max')) || 100;
  const percent = (value / maxValue * 100).toFixed(1);

  // CSS 動畫
  bar.style.width = `${percent}%`;
  percentLabel.textContent = `${percent}%`;
});
```

##### 🔍 日期篩選

**localStorage 持久化**:
```javascript
let rangeDays = localStorage.getItem('filter-days') || '0';
```

**篩選選項**:
- 全部（0 天）
- 最近 7 天
- 最近 30 天
- 最近 90 天

#### 使用場景

1. **進入結果頁** → 載入前 20 筆結果
2. **滾動到底部** → 點擊「載入更多」→ 載入下 20 筆
3. **切換日期篩選** → 重置並重新載入
4. **查看圖表** → 自動渲染嵌入的圖表
5. **展開詳細資訊** → 點擊卡片查看完整內容

#### API 端點

- `GET /get-results?start=0&limit=20&days=7` - 分批查詢結果
- `GET /get-chart-data/:caseId` - 獲取圖表數據（如需）

---

## 🔧 通用功能

### 1. 深色模式

**所有頁面共用**:
```javascript
const isDark = localStorage.getItem("dark-mode") === "true";
document.body.classList.toggle("dark-mode", isDark);

toggleBtn.onclick = () => {
  const nowDark = document.body.classList.toggle("dark-mode");
  localStorage.setItem("dark-mode", nowDark);
  toggleBtn.innerHTML = nowDark ? "🌞 淺色模式" : "🌙 深色模式";
};
```

**持久化**: 使用 localStorage 保存狀態

---

### 2. 側邊欄折疊

**響應式布局**:
```javascript
const isCollapsed = localStorage.getItem("sidebarCollapsed") === "true";
document.body.classList.toggle("sidebar-collapsed", isCollapsed);

sidebarToggle.onclick = () => {
  const collapsed = document.body.classList.toggle("sidebar-collapsed");
  localStorage.setItem("sidebarCollapsed", collapsed);
  sidebarToggle.textContent = collapsed ? "→" : "←";
};
```

---

### 3. AJAX 錯誤處理

**統一錯誤處理模式**:
```javascript
fetch('/api/endpoint')
  .then(res => {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  })
  .then(data => {
    // 處理數據
  })
  .catch(err => {
    console.error('請求失敗:', err);
    alert('操作失敗，請稍後再試');
  });
```

---

### 4. Bootstrap Modal 管理

**標準 Modal 初始化**:
```javascript
const modal = new bootstrap.Modal(
  document.getElementById('myModal'),
  {
    backdrop: 'static',  // 點擊背景不關閉
    keyboard: false      // ESC 不關閉
  }
);

modal.show();   // 顯示
modal.hide();   // 隱藏
```

---

## 📊 文件統計

### 代碼規模

| 檔案 | 大小 | 估計行數 | 主要功能 |
|------|------|---------|---------|
| FrontEnd.js | 43 KB | ~1,200 行 | 文件上傳、進度追蹤 |
| system_settings.js | 19 KB | ~630 行 | 系統設定統一管理 ⭐ |
| result.js | 18 KB | ~500 行 | 結果展示、分批載入 |
| chat_ui.js | 16 KB | ~450 行 | RAG 聊天界面 |
| cluster_trigger.js | 16 KB | ~450 行 | 聚類觸發與管理 |
| history.js | 8.7 KB | ~250 行 | 歷史記錄分頁 |
| manual_input.js | 8.3 KB | ~230 行 | 手動輸入管理 |
| **總計** | **~130 KB** | **~3,710 行** | - |

### 功能分布

| 功能類別 | 涉及檔案 | 佔比 |
|---------|---------|------|
| 上傳與處理 | FrontEnd.js | 32% |
| 結果展示 | result.js, cluster_trigger.js | 26% |
| 系統配置 | system_settings.js | 15% ⭐ |
| AI 互動 | chat_ui.js | 12% |
| 歷史管理 | history.js, manual_input.js | 14% |

---

## 🔗 依賴關係

### 外部庫

1. **jQuery 3.x**
   - AJAX 請求
   - DOM 操作
   - 事件處理

2. **Bootstrap 5.x**
   - Modal 組件
   - Toast 通知
   - Collapse 折疊面板
   - Responsive Grid

3. **Font Awesome** (可選)
   - 圖示庫

### 內部依賴

**CSS 文件**:
- `/static/css/style.css` - 主樣式
- `/static/css/dark-mode.css` - 深色模式
- `/static/css/sidebar.css` - 側邊欄樣式

**其他 JS**:
- `/static/charts/resultViz.js` - 圖表可視化
- `/static/js/utils.js` - 工具函數（如存在）

**模板**:
- `/templates/base.html` - 基礎模板
- `/templates/*.html` - 各頁面模板

---

## 🎯 API 端點總覽

### 文件上傳與處理

| 端點 | 方法 | 用途 | 使用檔案 |
|------|------|------|---------|
| `/upload` | POST | 上傳 Excel | FrontEnd.js |
| `/get-progress` | GET | 查詢處理進度 | FrontEnd.js |
| `/cluster` | POST | 觸發聚類分析 | cluster_trigger.js |

### 結果查詢

| 端點 | 方法 | 用途 | 使用檔案 |
|------|------|------|---------|
| `/get-results` | GET | 分批查詢結果 | result.js |
| `/list-summaries` | GET | 列出 Summary 文件 | cluster_trigger.js |
| `/list-clustered` | GET | 列出 Clustered 文件 | cluster_trigger.js |
| `/history-list` | GET | 分頁查詢歷史 | history.js |

### RAG 聊天

| 端點 | 方法 | 用途 | 使用檔案 |
|------|------|------|---------|
| `/chat` | POST | 發送 RAG 查詢 | chat_ui.js |
| `/chat-history` | GET | 獲取對話歷史 | chat_ui.js |

### 系統設定管理

| 端點 | 方法 | 用途 | 使用檔案 |
|------|------|------|---------|
| `/api/v2/config/weight` | GET/POST | 總體權重管理 | system_settings.js |
| `/api/v2/config/risk-weights` | GET/POST | 風險權重管理 | system_settings.js |
| `/api/v2/config/risk-sentences` | GET/POST/PUT/DELETE | 風險語句 CRUD | system_settings.js |
| `/api/v2/gpt-prompts` | GET/POST/DELETE | Prompt 管理 | system_settings.js |
| `/api/v2/gpt-prompt-map` | GET/POST | Prompt 映射配置 | system_settings.js |

### 手動輸入

| 端點 | 方法 | 用途 | 使用檔案 |
|------|------|------|---------|
| `/add-sentence` | POST | 新增句子 | manual_input.js |
| `/get-sentences` | GET | 獲取所有句子 | manual_input.js |
| `/update-sentence/:id` | PUT | 更新句子 | manual_input.js |
| `/delete-sentence/:id` | DELETE | 刪除句子 | manual_input.js |

---

## 🚀 性能優化建議

### 1. 分批載入優化

**當前**:
```javascript
const limit = 20;  // 固定每次 20 筆
```

**優化建議**:
- 根據螢幕大小動態調整（手機 10 筆，桌面 30 筆）
- 使用虛擬滾動（Virtual Scrolling）處理大量數據
- 實作無限滾動替代「載入更多」按鈕

### 2. AJAX 請求優化

**當前問題**:
- 無請求合併（Request Batching）
- 無請求取消機制

**建議**:
```javascript
// 使用 AbortController 取消請求
const controller = new AbortController();

fetch('/api/endpoint', { signal: controller.signal })
  .then(/* ... */);

// 需要時取消
controller.abort();
```

### 3. 輪詢優化

**當前 FrontEnd.js**:
```javascript
setInterval(() => {
  fetch('/get-progress')
    .then(/* ... */);
}, 700);  // 固定 700ms
```

**優化建議**:
- 使用 WebSocket 替代輪詢（即時推送）
- 實作指數退避（Exponential Backoff）
- 完成後立即停止輪詢

**WebSocket 範例**:
```javascript
const ws = new WebSocket('ws://localhost:5000/ws/progress');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  appendLogMessage(data.message);
};
```

### 4. LocalStorage 優化

**當前問題**:
- 多處直接操作 localStorage
- 無容量檢查
- 無過期機制

**建議封裝**:
```javascript
// utils/storage.js
class Storage {
  static set(key, value, ttl = null) {
    const item = {
      value,
      expiry: ttl ? Date.now() + ttl : null
    };
    localStorage.setItem(key, JSON.stringify(item));
  }

  static get(key) {
    const itemStr = localStorage.getItem(key);
    if (!itemStr) return null;

    const item = JSON.parse(itemStr);
    if (item.expiry && Date.now() > item.expiry) {
      localStorage.removeItem(key);
      return null;
    }
    return item.value;
  }
}
```

### 5. 圖表渲染優化

**當前**:
```javascript
Promise.resolve().then(() => {
  window.renderAllCharts();  // 一次渲染所有圖表
});
```

**優化建議**:
- 使用 Intersection Observer 懶加載圖表
- 僅渲染可見區域的圖表
- 離開視窗時釋放圖表資源

```javascript
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      renderChart(entry.target);
    }
  });
});

document.querySelectorAll('.chart-container').forEach(el => {
  observer.observe(el);
});
```

---

## ⚠️ 已知問題

### 1. 錯誤處理不一致

**問題**: 各檔案的錯誤處理方式不同
- 有的使用 `alert()`
- 有的使用 `console.error()`
- 有的靜默失敗

**建議**: 統一使用 Toast 通知或錯誤 Modal

### 2. 硬編碼值

**問題**: 魔術數字散佈在各處
```javascript
const limit = 20;           // result.js
const summaryLimit = 20;    // cluster_trigger.js
const pageSize = 3;         // history.js
```

**建議**: 集中配置
```javascript
// config.js
export const CONFIG = {
  PAGINATION: {
    RESULT_LIMIT: 20,
    SUMMARY_LIMIT: 20,
    HISTORY_PAGE_SIZE: 3
  },
  POLLING: {
    INTERVAL: 700,
    TIMEOUT: 30000
  }
};
```

### 3. 無 TypeScript

**問題**: 純 JavaScript，缺乏類型檢查

**風險**:
- API 響應格式變更難以察覺
- 函數參數錯誤在運行時才發現

**建議**: 遷移至 TypeScript 或使用 JSDoc

### 4. 缺少單元測試

**當前狀況**: 無測試文件

**建議**:
- 使用 Jest 進行單元測試
- 測試關鍵函數（如 `renderMessage`, `riskLevelToClass`）
- 模擬 API 響應測試

---

## 🎓 開發指南

### 添加新頁面 JavaScript

**步驟**:

1. **創建新文件**
```bash
touch static/js/new_feature.js
```

2. **基礎結構**
```javascript
// new_feature.js
window.addEventListener("DOMContentLoaded", () => {
  // 初始化深色模式
  const isDark = localStorage.getItem("dark-mode") === "true";
  document.body.classList.toggle("dark-mode", isDark);

  // 初始化側邊欄
  const isCollapsed = localStorage.getItem("sidebarCollapsed") === "true";
  document.body.classList.toggle("sidebar-collapsed", isCollapsed);

  // 你的功能邏輯
  initFeature();
});

function initFeature() {
  // 實作功能
}
```

3. **在模板中引入**
```html
<!-- templates/new_feature.html -->
{% extends "base.html" %}

{% block scripts %}
<script src="{{ url_for('static', filename='js/new_feature.js') }}"></script>
{% endblock %}
```

4. **更新本 README**
   - 添加文件說明
   - 更新統計資訊

---

### 調試技巧

#### 1. 使用瀏覽器開發工具

**Network Tab**:
- 查看 AJAX 請求與響應
- 檢查狀態碼與錯誤訊息

**Console Tab**:
- 查看 `console.log()` 輸出
- 檢查 JavaScript 錯誤

**Application Tab**:
- 檢查 localStorage 內容
- 清除快取與存儲

#### 2. 添加調試日誌

```javascript
// 生產環境可禁用
const DEBUG = true;

function debugLog(msg, data = null) {
  if (!DEBUG) return;
  console.log(`[DEBUG] ${msg}`, data);
}

// 使用
debugLog('載入結果', resultData);
```

#### 3. 模擬 API 響應

```javascript
// 開發時使用假數據
const USE_MOCK = false;

async function fetchResults() {
  if (USE_MOCK) {
    return Promise.resolve({
      data: [/* 假數據 */],
      total: 100
    });
  }

  return fetch('/get-results').then(res => res.json());
}
```

---

### 最佳實踐

#### 1. 命名規範

- **函數名**: camelCase（`loadNextBatch`, `renderCard`）
- **常數**: UPPER_SNAKE_CASE（`HISTORY_MINUTES_LIMIT`）
- **私有函數**: 前綴 `_`（如 `_internalHelper`）

#### 2. 註釋規範

```javascript
/**
 * 載入下一批結果
 * @param {Object} weights - 權重配置
 * @param {string} filterStartDate - 篩選開始日期
 * @returns {Promise<void>}
 */
async function loadNextBatch(weights, filterStartDate) {
  // 實作
}
```

#### 3. 錯誤處理

```javascript
// ✅ 好的做法
try {
  const res = await fetch('/api/endpoint');
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.json();
  return data;
} catch (err) {
  console.error('請求失敗:', err);
  showErrorToast('操作失敗，請稍後再試');
  return null;
}

// ❌ 不好的做法
fetch('/api/endpoint')
  .then(res => res.json())
  .then(data => {
    // 沒有檢查 res.ok
    // 沒有錯誤處理
  });
```

#### 4. 防止重複請求

```javascript
let isLoading = false;

async function loadData() {
  if (isLoading) return;  // 防止重複
  isLoading = true;

  try {
    // 執行請求
  } finally {
    isLoading = false;  // 確保釋放鎖
  }
}
```

---

## 📞 常見問題

### Q1: 如何調整分頁大小？

**A**: 修改對應檔案的 `limit` 或 `pageSize` 常數：

```javascript
// result.js
const limit = 20;  // 改為 30

// history.js
let pageSize = 3;  // 改為 5
```

### Q2: 如何禁用輪詢改用 WebSocket？

**A**: 修改 `FrontEnd.js`:

```javascript
// 移除輪詢
// startProgressPolling();

// 改用 WebSocket
const ws = new WebSocket('ws://localhost:5000/ws/progress');
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  appendLogMessage(data.message);
};
```

### Q3: 如何添加新的 API 端點？

**A**: 三步驟：

1. **後端添加路由** (Analysis.py)
2. **前端發送請求** (對應 .js 文件)
3. **更新本 README** 的 API 端點表格

### Q4: 深色模式樣式不正確怎麼辦？

**A**: 檢查 CSS 是否正確設置：

```css
/* dark-mode.css */
body.dark-mode {
  background-color: #1a1a1a;
  color: #e0e0e0;
}

body.dark-mode .card {
  background-color: #2d2d2d;
  border-color: #444;
}
```

### Q5: 如何測試 JavaScript 代碼？

**A**: 使用瀏覽器 Console 直接調用函數：

```javascript
// 在 Console 輸入
loadNextBatch({}, null);  // 測試載入功能
renderMessage("測試訊息");  // 測試渲染
```

---

## 🏆 總結

### 核心功能

`static/js/` 目錄包含 7 個核心前端模組：

1. **FrontEnd.js** - 文件上傳與進度追蹤（核心）
2. **system_settings.js** - 系統設定統一管理 ⭐ NEW
3. **result.js** - 結果展示與分批載入
4. **chat_ui.js** - RAG 聊天界面
5. **cluster_trigger.js** - 聚類管理
6. **history.js** - 歷史記錄
7. **manual_input.js** - 手動輸入

### 設計優點

✅ **模組化** - 每個頁面獨立 JS 文件
✅ **響應式** - 支援手機、平板、桌面
✅ **持久化** - localStorage 保存用戶設置
✅ **錯誤處理** - try-catch 與 Promise 錯誤捕獲
✅ **用戶體驗** - 深色模式、進度提示、動畫效果

### 改進空間

⚠️ **統一配置** - 集中管理魔術數字
⚠️ **WebSocket** - 替代輪詢提升效率
⚠️ **測試覆蓋** - 添加單元測試
⚠️ **TypeScript** - 引入類型檢查
⚠️ **打包優化** - 使用 Webpack/Vite 打包

---

**最後更新**: 2025-11-22
**維護者**: Claude Code
**版本**: 1.1.0 (系統設定統一管理更新)

**相關文檔**:
- 專案說明: `/CLAUDE.md`
- 系統架構: `/docs/flow/1-system-architecture.md`
- CSS 文檔: `/static/css/README.md`
- 模板文檔: `/templates/README.md`
