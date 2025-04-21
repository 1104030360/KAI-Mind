# Charts - 圖表視覺化模組

本目錄包含系統的圖表渲染相關 JavaScript 模組,負責在結果頁面中產生視覺化圖表。

---

## 📁 目錄結構

```
static/charts/
├── README.md         # 本檔案 - 圖表模組說明
└── resultViz.js      # 雷達圖渲染模組 (88 行)
```

---

## 📊 圖表模組概覽

### `resultViz.js` - 雷達圖渲染模組

**用途**: 在工單分析結果頁面中渲染風險評分的雷達圖 (Radar Chart)

**技術棧**:
- Chart.js (CDN 載入: `https://cdn.jsdelivr.net/npm/chart.js`)
- Vanilla JavaScript (無 jQuery 依賴)

**主要功能**:
- 自動偵測頁面中所有工單卡片 (`.card`)
- 為每張卡片產生風險評分雷達圖
- 支援深色模式自動切換配色
- 自適應響應式設計

---

## 🎯 核心函數

### `window.renderAllCharts()`

**描述**: 全域函數,渲染頁面中所有工單卡片的雷達圖

**呼叫時機**:
- 頁面載入完成後自動呼叫 (`result.js` 中觸發)
- 深色模式切換時重新渲染

**工作流程**:

```javascript
1. 掃描所有 .card 元素
   ↓
2. 提取 .card-visual-area 容器中的分數資料屬性
   - data-severity   (嚴重性分數, 範圍: 0-10)
   - data-frequency  (頻率分數, 範圍: 0-20)
   - data-impact     (影響分數, 範圍: 0-30)
   ↓
3. 正規化分數到 0-1 區間
   - severity = severityRaw / 10
   - frequency = frequencyRaw / 20
   - impact = impactRaw / 30
   ↓
4. 建立 Canvas 元素 (800x800)
   ↓
5. 使用 Chart.js 渲染雷達圖
   - 類型: 'radar'
   - 三個維度: Severity, Frequency, Impact
   - 根據深色模式調整配色
   ↓
6. 插入至 .card-visual-area 容器
```

---

## 📐 雷達圖配置

### 分數維度

| 維度 | 原始範圍 | 正規化範圍 | 說明 |
|------|---------|----------|------|
| **Severity** (嚴重性) | 0-10 | 0-1 | 問題的嚴重程度 |
| **Frequency** (頻率) | 0-20 | 0-1 | 問題出現的頻率 |
| **Impact** (影響) | 0-30 | 0-1 | 問題造成的影響範圍 |

### 圖表樣式配置

#### 深色模式配色

```javascript
{
  backgroundColor: 'rgba(120, 140, 255, 0.08)',  // 淡藍色填充
  borderColor: 'rgba(54, 162, 235, 1)',          // 藍色邊框
  pointBackgroundColor: 'rgba(54, 162, 235, 1)', // 藍色資料點
  gridColor: 'rgba(255,255,255,0.1)',            // 淡白色網格
  angleLines: 'rgba(255,255,255,0.15)',          // 淡白色角度線
  labelColor: '#eee',                            // 淡白色標籤
  titleColor: '#ffb347'                          // 橘黃色標題
}
```

#### 淺色模式配色

```javascript
{
  backgroundColor: 'rgba(0, 123, 255, 0.12)',    // 淡藍色填充
  borderColor: 'rgba(0, 123, 255, 0.8)',         // 藍色邊框
  pointBackgroundColor: 'rgba(0, 123, 255, 1)',  // 藍色資料點
  gridColor: 'rgba(100, 100, 100, 0.2)',         // 灰色網格
  angleLines: 'rgba(100, 100, 100, 0.25)',       // 灰色角度線
  labelColor: '#333',                            // 深灰色標籤
  titleColor: '#333'                             // 深灰色標題
}
```

### Canvas 尺寸

```javascript
canvas.width = 800;   // 寬度 800px
canvas.height = 800;  // 高度 800px
```

**說明**: 固定尺寸確保圖表比例一致,響應式由 `responsive: true` 配合容器調整

---

## 🔗 整合方式

### HTML 結構要求

**卡片容器結構**:

```html
<div class="card">
  <!-- 其他卡片內容 -->

  <div class="card-visual-area"
       data-severity="7.5"
       data-frequency="12.0"
       data-impact="18.0">
    <!-- Chart.js 會在這裡插入 Canvas -->
  </div>
</div>
```

**必要屬性**:
- `.card-visual-area` - 圖表容器 (class)
- `data-severity` - 嚴重性分數 (0-10)
- `data-frequency` - 頻率分數 (0-20)
- `data-impact` - 影響分數 (0-30)

### JavaScript 載入順序

**templates/result.html 載入順序**:

```html
<!-- 1. Chart.js CDN (必須先載入) -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<!-- 2. 系統 JS -->
<script src="{{ url_for('static', filename='js/result.js') }}"></script>

<!-- 3. 圖表渲染模組 (最後載入) -->
<script src="{{ url_for('static', filename='charts/resultViz.js') }}"></script>
```

**呼叫時機** (`result.js` 中):

```javascript
// 頁面載入完成後
document.addEventListener('DOMContentLoaded', function() {
  // ... 其他初始化

  // 渲染所有圖表
  window.renderAllCharts();
});

// 深色模式切換時重新渲染
document.getElementById('darkModeToggle').addEventListener('click', function() {
  // ... 切換深色模式

  // 重新渲染圖表以更新配色
  window.renderAllCharts();
});
```

---

## 🎨 視覺化範例

### 雷達圖結構

```
              Severity (嚴重性)
                    △
                   /|\
                  / | \
                 /  |  \
                /   |   \
               /    |    \
              /     |     \
Frequency ◄─────────●─────────► Impact
(頻率)             ↓           (影響)
```

### 實際顯示

- **標題**: "分數雷達圖" (靠左對齊, 粗體 16px)
- **三個維度標籤**: Severity, Frequency, Impact (粗體 12px)
- **刻度範圍**: 0.0 ~ 1.0 (五等分: 0.0, 0.2, 0.4, 0.6, 0.8, 1.0)
- **填充區域**: 半透明藍色,顯示風險評分覆蓋範圍
- **邊框線**: 實心藍色線條 (2px 寬度)
- **資料點**: 藍色圓點標記

---

## 🔧 技術細節

### 深色模式偵測

```javascript
const isDark = document.body.classList.contains('dark-mode');
```

**說明**: 檢查 `<body>` 是否有 `.dark-mode` class 來決定配色方案

### 正規化計算

```javascript
// 嚴重性: 0-10 → 0-1
const severity = (severityRaw / 10).toFixed(2);

// 頻率: 0-20 → 0-1
const frequency = (frequencyRaw / 20).toFixed(2);

// 影響: 0-30 → 0-1
const impact = (impactRaw / 30).toFixed(2);
```

**目的**: 統一三個維度的範圍,確保雷達圖比例正確

### 容器清空策略

```javascript
chartWrapper.innerHTML = '';  // 清空舊圖表
const canvas = document.createElement('canvas');
chartWrapper.appendChild(canvas);
```

**說明**: 每次渲染前清空容器,避免重複渲染造成的記憶體洩漏

---

## 🚀 使用範例

### 基本使用

```javascript
// 自動渲染所有圖表
window.renderAllCharts();
```

### 在 AJAX 更新後重新渲染

```javascript
// 動態載入新工單後
$.ajax({
  url: '/api/load-more-tickets',
  success: function(data) {
    // 將新工單 HTML 插入頁面
    $('#ticket-container').append(data.html);

    // 重新渲染所有圖表 (包含新增的)
    window.renderAllCharts();
  }
});
```

### 單獨處理某個圖表

```javascript
// 如果只想渲染特定卡片的圖表
const card = document.getElementById('ticket-123');
const chartWrapper = card.querySelector('.card-visual-area');

if (chartWrapper) {
  const severity = parseFloat(chartWrapper.getAttribute('data-severity')) / 10;
  const frequency = parseFloat(chartWrapper.getAttribute('data-frequency')) / 20;
  const impact = parseFloat(chartWrapper.getAttribute('data-impact')) / 30;

  // 建立圖表...
}
```

---

## 📊 Chart.js 配置選項

### 完整配置物件

```javascript
{
  type: 'radar',
  data: {
    labels: ['Severity', 'Frequency', 'Impact'],
    datasets: [{
      label: '分數',
      data: [severity, frequency, impact],
      fill: true,
      backgroundColor: '...',
      borderColor: '...',
      pointBackgroundColor: '...',
      borderWidth: 2
    }]
  },
  options: {
    responsive: true,           // 自適應容器大小
    maintainAspectRatio: false, // 不維持寬高比,允許拉伸
    scales: {
      r: {                      // 雷達圖徑向軸配置
        min: 0,
        max: 1,
        grid: { color: '...' },
        angleLines: { color: '...' },
        pointLabels: {
          color: '...',
          font: { size: 12, weight: 'bold' }
        },
        ticks: {
          color: '...',
          backdropColor: 'transparent'  // 刻度背景透明
        }
      }
    },
    plugins: {
      legend: { display: false },  // 隱藏圖例
      title: {
        display: true,
        text: '　　　　　　　 分數雷達圖',
        align: 'start',
        color: '...',
        font: { size: 16, weight: 'bold' },
        padding: { top: 10, bottom: 20 }
      }
    }
  }
}
```

---

## 🐛 已知問題與注意事項

### 1. 標題對齊使用全形空格

```javascript
text: '\u3000\u3000\u3000\u3000\u3000\u3000\u3000 分數雷達圖'
```

**說明**: 使用全形空格 (`\u3000`) 來調整標題位置,而非 CSS margin
**原因**: Chart.js 的 `align: 'start'` 有時不夠精確,用空格微調較穩定

### 2. 固定 Canvas 尺寸

```javascript
canvas.width = 800;
canvas.height = 800;
```

**影響**: Canvas 固定為 800x800,由 CSS 縮放
**注意**: 若需修改尺寸,建議保持正方形 (width = height),確保雷達圖不變形

### 3. 深色模式切換需重新渲染

**原因**: Chart.js 的配色在初始化時決定,無法動態更新
**解決方案**: 深色模式切換時呼叫 `window.renderAllCharts()` 完全重繪

### 4. 記憶體管理

**問題**: 重複渲染可能導致 Chart.js 實例累積
**當前做法**: 使用 `innerHTML = ''` 清空容器,依賴 Chart.js 的自動清理
**建議**: 若遇到效能問題,可儲存 Chart 實例並手動呼叫 `.destroy()`

---

## 🔍 除錯與開發

### Console 日誌

```javascript
console.log('正規化分數:', { severity, frequency, impact });
```

**位置**: 第 17 行
**用途**: 在瀏覽器 Console 中查看每張卡片的正規化分數
**建議**: 生產環境可移除此行以減少 console 輸出

### 常見問題排查

#### 圖表未顯示

1. 檢查 Chart.js CDN 是否載入成功
   ```javascript
   console.log(typeof Chart);  // 應顯示 "function"
   ```

2. 檢查 `.card-visual-area` 是否存在
   ```javascript
   console.log(document.querySelectorAll('.card-visual-area').length);
   ```

3. 檢查 data 屬性是否正確
   ```javascript
   document.querySelectorAll('.card-visual-area').forEach(el => {
     console.log({
       severity: el.getAttribute('data-severity'),
       frequency: el.getAttribute('data-frequency'),
       impact: el.getAttribute('data-impact')
     });
   });
   ```

#### 圖表顯示異常

1. **圖表變形**: 檢查 Canvas 尺寸是否為正方形
2. **配色錯誤**: 確認 `document.body.classList.contains('dark-mode')` 回傳正確
3. **刻度範圍錯誤**: 確認正規化計算正確 (除以 10, 20, 30)

---

## 📝 修改指南

### 修改圖表尺寸

```javascript
// 位置: 第 21-22 行
canvas.width = 1000;   // 修改寬度
canvas.height = 1000;  // 修改高度 (建議保持正方形)
```

### 修改配色方案

```javascript
// 位置: 第 35-38 行 (深色模式)
backgroundColor: 'rgba(120, 140, 255, 0.08)',  // 填充色
borderColor: 'rgba(54, 162, 235, 1)',          // 邊框色
pointBackgroundColor: 'rgba(54, 162, 235, 1)', // 資料點色
```

### 修改標籤字型大小

```javascript
// 位置: 第 57 行
font: { size: 14, weight: 'bold' }  // 原為 12
```

### 修改標題文字

```javascript
// 位置: 第 70 行
text: '風險評估圖表',  // 替換原有標題
```

### 新增第四個維度

```javascript
// 1. 修改 labels
labels: ['Severity', 'Frequency', 'Impact', 'NewDimension'],

// 2. 修改 data
data: [severity, frequency, impact, newValue],

// 3. 調整刻度 (如果新維度範圍不同)
const newValue = (newRaw / maxNewValue).toFixed(2);
```

---

## 🎯 效能優化建議

### 1. 批次渲染

```javascript
// 避免在迴圈中多次呼叫
for (let i = 0; i < newTickets.length; i++) {
  window.renderAllCharts();  // ❌ 每次都重繪所有圖表
}

// 建議: 插入完成後統一渲染
for (let i = 0; i < newTickets.length; i++) {
  appendTicket(newTickets[i]);
}
window.renderAllCharts();  // ✅ 僅渲染一次
```

### 2. 使用 IntersectionObserver 延遲載入

```javascript
// 僅渲染可見區域的圖表
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      renderChart(entry.target);
      observer.unobserve(entry.target);
    }
  });
});

document.querySelectorAll('.card-visual-area').forEach(el => {
  observer.observe(el);
});
```

### 3. 快取 Chart 實例

```javascript
// 儲存 Chart 實例避免重複建立
const chartInstances = new Map();

function renderChart(element) {
  const id = element.dataset.id;

  // 銷毀舊實例
  if (chartInstances.has(id)) {
    chartInstances.get(id).destroy();
  }

  // 建立新實例並快取
  const chart = new Chart(canvas, config);
  chartInstances.set(id, chart);
}
```

---

## 📚 相關文檔

### 系統內部文檔
- `/static/js/result.js` - 結果頁面主邏輯
- `/static/css/result.css` - 結果頁面樣式
- `/templates/result.html` - 結果頁面模板

### 外部文檔
- [Chart.js 官方文檔](https://www.chartjs.org/docs/latest/)
- [Chart.js Radar Chart](https://www.chartjs.org/docs/latest/charts/radar.html)
- [Chart.js Configuration](https://www.chartjs.org/docs/latest/configuration/)

### 專案文檔
- `/docs/README.md` - 專案文檔總覽
- `/CLAUDE.md` - 專案技術說明

---

## 🔄 版本歷史

| 日期 | 版本 | 變更內容 |
|------|------|---------|
| 2024-08-28 | 1.0.0 | 初始版本,支援三維度雷達圖與深色模式 |
| 2025-10-30 | 1.0.1 | 新增 README 文檔 |

---

## 👨‍💻 維護建議

### 定期檢查
- ✅ Chart.js CDN 版本是否需要更新
- ✅ 配色方案是否符合設計規範
- ✅ 效能是否隨工單數量增加而下降

### 未來改進方向
- 🔄 支援動態更新 (不重繪整個圖表)
- 🎨 支援自訂配色主題
- 📊 支援更多圖表類型 (折線圖、長條圖)
- 💾 圖表實例記憶體管理優化
- 📱 移動裝置觸控交互優化

---

**最後更新**: 2025-10-30
**維護者**: Claude Code
**圖表庫**: Chart.js (CDN)
**相容性**: Chrome 90+, Firefox 88+, Safari 14+, Edge 90+
