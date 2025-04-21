# Templates Directory

此目录包含了資料分析系统的所有 Jinja2 HTML 模板文件，用于渲染系统的各个功能页面。

## 目录结构

```
templates/
├── base.html              # 基础模板（所有页面继承）
├── FrontEnd.html          # 主页/上传分析页面
├── chat.html              # RAG 聊天界面（Helpdesk）
├── generate_cluster.html  # 分群产生页面
├── system_settings.html   # 系統設定統一管理（⭐ NEW 2025-11-22）
├── history.html           # 历史纪录页面
├── manual_input.html      # 语句资料库管理页面
└── result.html            # 分析结果页面
```

> ⚠️ **DEPRECATED** (2025-11-22): `gpt_prompt.html` 已被移除，功能已整合至 `system_settings.html`

```
```

## 核心模板

### base.html (2.9KB)
**基础模板** - 所有其他模板继承的父模板

**功能：**
- 统一的侧边栏导航系统
- 深色模式切换功能（localStorage 持久化）
- 侧边栏折叠/展开功能
- 共同的依赖库引入：
  - Bootstrap 5.3.2
  - jQuery 3.7.0
  - DataTables 1.13.6
  - Font Awesome 6.0
  - Google Fonts (Inter)

**Jinja2 区块：**
- `{% block title %}` - 页面标题
- `{% block head %}` - 自定义 head 内容
- `{% block content %}` - 主要内容区
- `{% block scripts %}` - 自定义脚本

**相关路由：**
- `/` - 上传分析
- `/result` - 分析结果
- `/history` - 历史纪录

**关键特性：**
- 默认启用深色模式 (`<body class="dark-mode">`)
- 响应式侧边栏（固定宽度 240px）
- LocalStorage 状态管理

---

## 功能页面模板

### FrontEnd.html (22KB)
**主页面 / 上传分析页面**

**路由：** `/` (Analysis.py)

**主要功能：**
- Excel 文件上传界面（.xlsx, 10MB 限制）
- 实时知识库建置状态栏
- Socket.IO 集成用于实时进度更新
- 文件重复检测与确认机制

**模态框组件：**
- `#kbFinishedModal` - 知识库建置完成提示
- `#kbLockModal` - 知识库建置中，禁止跳页提示
- `#duplicateConfirmModal` - 文件内容重复确认

**相关 CSS：**
- `FrontEndCss.css`

**关键元素：**
- `#kbStatusBar` - 顶部知识库状态栏
- `#showLogModalBtn` - 查看分析进度按钮

**依赖库：**
- Socket.IO 4.5.4 (WebSocket 通信)
- Bootstrap 5 Modals

---

### chat.html (7.2KB)
**RAG 聊天界面（Helpdesk）**

**路由：** `/chat` (Analysis.py)

**主要功能：**
- 离线 GPT 聊天室界面
- 基于 RAG 的知识库查询
- 实时对话消息流
- 上下文记忆功能（chat_history/）

**模态框组件：**
- `#kbLockModal` - 数据处理中提示
- `#chatSuccessModal` - 消息发送成功提示
- `#kbFinishedModal` - 知识库建置完成提示

**相关 CSS：**
- `FrontEndCss.css`
- `chat_ui.css`

**关键元素：**
- `#chatBox` - 聊天消息容器
- `.msg.user` - 用户消息样式
- `.msg.assistant` - AI 回复样式

**后端集成：**
- gptChat.py (RAG 多代理系统)
- agents/ (Semantic, SQL, Hybrid, Follow-up agents)

**特性：**
- 深色模式友善设计
- Markdown 格式支持
- 滚动平滑效果

---

### generate_cluster.html (13KB)
**分群产生页面**

**路由：** `/generate_cluster` (Analysis.py)

**主要功能：**
- KMeans 聚类分析
- HDBSCAN 密度聚类
- UMAP 降维可视化
- LLM 自动命名聚类

**相关 CSS：**
- `FrontEndCss.css`
- `generate_cluster.css`

**依赖库：**
- Bootstrap 5
- DataTables 1.13.6
- Bootstrap Icons 1.10.5

**完整侧边栏：**
包含所有 7 个功能模块的导航链接

**关键功能：**
- 聚类算法选择
- 参数调整界面
- 结果预览与导出
- 颜色编码批次管理

---

### gpt_prompt.html (12KB)
**AI 分析设定页面**

**路由：** `/gpt_prompt` (Analysis.py)

**主要功能：**
- GPT Prompt 模板管理
- 系统提示词编辑
- 分析参数配置
- 预设模板切换

**相关 CSS：**
- `FrontEndCss.css`
- `manual_input.css`
- `gpt_prompt.css` (宽屏布局优化)

**特殊样式：**
- `.gpt-wide-card` - 75% 视窗宽度卡片
- 大型 textarea 编辑区
- 语法高亮提示

**配置项：**
- 问题摘要 Prompt
- 解决方案 Prompt
- 聚类命名 Prompt
- 风险评分规则

---

### history.html (6.2KB)
**历史纪录页面**

**路由：** `/history` (Analysis.py)

**主要功能：**
- 显示所有历史分析记录
- 文件列表与元数据
- 快速预览与下载
- 批量删除功能

**相关 CSS：**
- `history.css`

**依赖库：**
- DataTables 1.13.6 (表格排序/搜索)
- Bootstrap Icons 1.10.5

**关键功能：**
- `#clearAllBtn` - 一键清空所有资料按钮（危险操作）
- 文件路径显示
- 分析日期时间戳
- 快速导航到结果页

**数据来源：**
- `excel_result_Clustered/` 目录
- `excel_result_Unclustered/` 目录

---

### manual_input.html (12KB)
**语句资料库管理页面**

**路由：** `/manual_input` (Analysis.py)

**主要功能：**
- 语意比对语句的 CRUD 操作
- 手动添加问题/解决方案对
- 批量导入功能
- 语句相似度检测

**相关 CSS：**
- `FrontEndCss.css`
- `manual_input.css`

**数据存储：**
- SQLite database (resultDB.db)
- FAISS vector index

**表单字段：**
- 问题描述 (text)
- 解决方案 (text)
- 子类别 (subcategory)
- 配置项 (configurationItem)
- 角色组件 (roleComponent)
- 位置 (location)

**特性：**
- 实时语意搜索
- 重复检测
- 自动向量化
- 知识库同步

---

### result.html (4.8KB)
**分析结果页面**

**路由：** `/result` (Analysis.py)

**主要功能：**
- 显示最新分析结果
- 数据统计视图
- Excel 文件预览
- 下载分析报告

**相关 CSS：**
- `result.css`

**可视化组件：**
- 聚类分布图
- 风险等级统计
- 类别分布饼图
- 时间序列趋势

**依赖库：**
- Chart.js (可能)
- DataTables (表格展示)

**特性：**
- 知识库完成模态框（注释状态）
- 响应式卡片布局
- 深色模式支持

---

## 共通元素

### 侧边栏导航
所有完整页面（除 base.html）都包含以下导航项：

```html
<div class="sidebar">
  <ul>
    <li onclick="navigateTo1('upload')">上傳分析</li>
    <li onclick="navigateTo1('result')">分析結果</li>
    <li onclick="navigateTo1('history')">歷史紀錄</li>
    <li onclick="navigateTo1('cluster')">分群產生</li>
    <li onclick="navigateTo1('manual')">語句資料庫</li>
    <li onclick="navigateTo1('gpt_prompt')">AI 分析設定</li>
    <li onclick="navigateTo1('chat')">Helpdesk (Coming Soon)</li>
  </ul>
  <button id="toggleDarkMode">🌙 深色模式</button>
  <button onclick="toggleSidebar()">←</button>
</div>
```

### 知识库状态栏
大多数页面包含的共用组件：

```html
<div id="kbStatusBar" style="display: none;">
  正在建立知識庫，請稍候<span class="dots"></span>
  <button id="showLogModalBtn">🔎 查看分析進度</button>
</div>
```

**触发条件：**
- `/kb-status` 返回 `is_building: true`
- 通过 JavaScript 动态显示/隐藏

### 深色模式实现
所有页面默认启用深色模式：

```html
<body class="dark-mode">
```

**切换逻辑：**
```javascript
localStorage.getItem('dark-mode')  // 'true' | 'false'
document.body.classList.toggle('dark-mode')
```

**CSS 变量：**
- 浅色: `#f5f6fa` (背景), `#2c3e50` (文字)
- 深色: `#0f1020` (背景), `#c7cfff` (文字)

---

## 依赖关系图

```
base.html (基础层)
    ├── FrontEndCss.css (所有页面)
    ├── Bootstrap 5.3.2
    ├── jQuery 3.7.0
    ├── DataTables 1.13.6
    └── Font Awesome 6.0

FrontEnd.html
    ├── Socket.IO 4.5.4
    └── Bootstrap Modals

chat.html
    └── chat_ui.css (专用样式)

generate_cluster.html
    ├── generate_cluster.css
    └── Bootstrap Icons 1.10.5

gpt_prompt.html
    ├── manual_input.css
    └── gpt_prompt.css (宽屏布局)

history.html
    ├── history.css
    └── DataTables (排序/搜索)

manual_input.html
    └── manual_input.css

result.html
    └── result.css
```

---

## 路由映射

| 模板 | 路由 | HTTP 方法 | 功能 |
|------|------|-----------|------|
| FrontEnd.html | `/` | GET | 主页/上传界面 |
| result.html | `/result` | GET | 显示分析结果 |
| history.html | `/history` | GET | 历史记录列表 |
| generate_cluster.html | `/generate_cluster` | GET | 聚类分析界面 |
| manual_input.html | `/manual_input` | GET | 语句数据库管理 |
| gpt_prompt.html | `/gpt_prompt` | GET/POST | AI 设定管理 |
| chat.html | `/chat` | GET | RAG 聊天界面 |

**后端文件：** Analysis.py (2615 lines)

---

## 模板继承示例

### 使用 base.html
```jinja2
{% extends "base.html" %}

{% block title %}我的页面标题{% endblock %}

{% block head %}
  <link rel="stylesheet" href="{{ url_for('static', filename='css/custom.css') }}">
{% endblock %}

{% block content %}
  <h1>页面内容</h1>
{% endblock %}

{% block scripts %}
  <script src="{{ url_for('static', filename='js/custom.js') }}"></script>
{% endblock %}
```

### 独立页面（不继承）
FrontEnd.html, chat.html 等是独立的完整 HTML 页面，包含完整的 `<html>`, `<head>`, `<body>` 结构。

**原因：**
- 需要自定义 Socket.IO 集成
- 特殊的模态框组件
- 不同的布局结构

---

## 国际化支持

**当前语言：** 繁体中文 (`zh-Hant`)

```html
<html lang="zh-Hant">
```

**UI 文字：**
- 所有界面文字使用繁体中文
- 按钮、标签、提示信息均为中文
- 后端日志和注释混合中英文

---

## 安全性注意事项

1. **无用户认证：** 系统设计为内部工具，无登入机制
2. **文件上传：** 限制 .xlsx 格式，10MB 大小
3. **XSS 防护：** Jinja2 自动转义，使用 `| safe` 需谨慎
4. **CSRF：** 使用 Flask session + SECRET_KEY
5. **路径遍历：** 文件操作使用 `secure_filename()`

---

## 开发建议

### 添加新页面
1. 在 `templates/` 创建新的 `.html` 文件
2. 继承 `base.html` 或创建独立页面
3. 在 `static/css/` 添加对应样式
4. 在 `Analysis.py` 添加路由
5. 更新 `base.html` 侧边栏导航

### 修改现有模板
1. 保持深色模式兼容性
2. 使用 Bootstrap 5 组件样式
3. 遵循现有命名规范（中文注释）
4. 测试侧边栏折叠功能
5. 确保 DataTables 初始化正确

### 调试技巧
- 使用浏览器开发者工具检查 Jinja2 渲染结果
- 检查 Flask 日志中的模板错误
- 验证静态文件路径 `url_for('static', filename='...')`
- 测试深色/浅色模式切换
- 检查 LocalStorage 数据持久化

---

## 相关文档

- **后端逻辑：** Analysis.py (Flask 应用主文件)
- **样式文件：** /static/css/README.md
- **JavaScript：** /static/js/ (8 个交互脚本)
- **项目总览：** /CLAUDE.md

---

## 更新日志

- **2025-01-XX：** 初始 README 创建
- **关键提交：**
  - `30fac41` - 新增 RAG 功能（chat.html）
  - `b94bfcc` - 增加本地 fallback（Ollama 集成）
  - `725031a` - 自动删除 CACHE（语意缓存管理）

---

## 技术栈总结

**模板引擎：** Jinja2 (Flask 内置)
**前端框架：** Bootstrap 5.3.2
**JavaScript 库：** jQuery 3.7.0, DataTables 1.13.6
**图标库：** Font Awesome 6.0, Bootstrap Icons 1.10.5
**字体：** Google Fonts - Inter
**实时通信：** Socket.IO 4.5.4
**语言：** 繁体中文 (zh-Hant)
