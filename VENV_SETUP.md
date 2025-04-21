# 虛擬環境設置指南

**日期**: 2025-11-05
**Python 版本**: 3.12.7
**環境類型**: macOS (Apple Silicon)

---

## 📋 目錄

1. [環境說明](#環境說明)
2. [快速開始](#快速開始)
3. [詳細步驟](#詳細步驟)
4. [驗證安裝](#驗證安裝)
5. [常見問題](#常見問題)
6. [維護操作](#維護操作)

---

## 環境說明

本項目使用 **Python 虛擬環境 (venv)** 來隔離依賴，避免污染系統全局環境。

### 為什麼使用虛擬環境？

- ✅ **隔離依賴**: 每個項目有獨立的依賴版本
- ✅ **避免衝突**: 不同項目的套件版本互不干擾
- ✅ **可重現性**: 確保在不同機器上環境一致
- ✅ **易於清理**: 可以隨時刪除虛擬環境重新開始

### 環境規格

```
Python 版本: 3.12.7
虛擬環境路徑: ./venv/
依賴清單: requirements_mac.txt (macOS 專用)
套件數量: 170+ 個
```

---

## 快速開始

### 1. 啟動虛擬環境

```bash
# macOS/Linux
source venv/bin/activate

# 你會看到命令提示符變化:
(venv) your-username@machine:~/IT_Ticket_System$
```

### 2. 運行應用

```bash
# 確保虛擬環境已啟動 (看到 (venv) 前綴)
python run_analysis.py

# 或直接啟動 Flask
python Analysis.py
```

### 3. 退出虛擬環境

```bash
deactivate
```

---

## 詳細步驟

### 初次設置（已完成）

虛擬環境已經為您設置好了！如果需要重新創建，按以下步驟：

#### Step 1: 刪除現有虛擬環境（如果存在）

```bash
rm -rf venv
```

#### Step 2: 創建虛擬環境

```bash
# 使用 Python 3.12（重要！）
python3.12 -m venv venv
```

**為什麼使用 Python 3.12？**
- 很多依賴（如 `pyautogen`）要求 Python < 3.13
- Python 3.13 會導致相容性問題

#### Step 3: 啟動虛擬環境

```bash
source venv/bin/activate
```

#### Step 4: 升級 pip

```bash
pip install --upgrade pip setuptools wheel
```

#### Step 5: 安裝依賴

```bash
# 使用 macOS 專用的 requirements 文件
pip install -r requirements_mac.txt
```

**為什麼使用 requirements_mac.txt？**
- 原始 `requirements.txt` 包含 Windows 專用套件（如 `pywin32`）
- `requirements_mac.txt` 已過濾掉不相容的套件
- UTF-16 編碼問題已處理

---

## 驗證安裝

### 方法 1: 檢查關鍵套件

```bash
python -c "
import flask
import openpyxl
import autogen
import sentence_transformers
import faiss
import spacy
import pandas
import numpy
import chromadb

print('✅ 所有關鍵套件已安裝')
"
```

### 方法 2: 列出所有已安裝套件

```bash
pip list
```

### 方法 3: 檢查套件版本

```bash
pip show flask
pip show autogen
pip show openpyxl
```

### 驗證結果示例

```
✅ flask                     v3.1.0
✅ openpyxl                  v3.1.5
✅ autogen                   v0.9.2
✅ sentence_transformers     v4.1.0
✅ faiss                     v1.11.0
✅ spacy                     v3.8.5
✅ pandas                    v2.2.3
✅ numpy                     v2.2.4
✅ chromadb                  v1.0.12
```

---

## 常見問題

### Q1: 如何知道虛擬環境是否已啟動？

**A**: 查看命令提示符前面是否有 `(venv)`：

```bash
# 已啟動
(venv) username@machine:~/project$

# 未啟動
username@machine:~/project$
```

### Q2: 為什麼看到 win32com 警告？

**A**: 這是正常的！`win32com` 是 Windows 專用套件，用於 Excel COM 自動化。在 macOS 上：

```python
⚠️ win32com not available (Windows only). Excel COM features disabled.
```

- 這不影響核心功能
- macOS 上使用 `openpyxl` 處理 Excel
- 只有 Windows 特定的功能會被禁用

### Q3: 忘記啟動虛擬環境會怎樣？

**A**: 如果忘記啟動虛擬環境，Python 會使用系統全局環境：

- ❌ 可能找不到已安裝的套件
- ❌ 可能使用錯誤的版本
- ❌ 可能污染全局環境

**解決方案**: 始終執行 `source venv/bin/activate` 後再運行程式。

### Q4: 如何在 IDE 中使用虛擬環境？

**A**: 配置 IDE 使用虛擬環境的 Python 解釋器：

#### VS Code
1. 打開命令面板 (Cmd+Shift+P)
2. 搜索 "Python: Select Interpreter"
3. 選擇 `./venv/bin/python`

#### PyCharm
1. Settings → Project → Python Interpreter
2. 點擊齒輪圖標 → Add
3. 選擇 "Existing environment"
4. 瀏覽到 `./venv/bin/python`

### Q5: 虛擬環境佔用多少空間？

**A**: 目前約 **2-3 GB**，包含：
- Python 解釋器
- 170+ 個套件
- 相關依賴和快取

### Q6: 可以提交虛擬環境到 Git 嗎？

**A**: **不可以！** `venv/` 目錄已在 `.gitignore` 中：

```bash
# .gitignore
venv/
*.pyc
__pycache__/
```

**原因**:
- 虛擬環境太大（2-3 GB）
- 與操作系統/硬體相關
- 可以從 `requirements_mac.txt` 重建

---

## 維護操作

### 更新依賴

```bash
# 啟動虛擬環境
source venv/bin/activate

# 更新單個套件
pip install --upgrade flask

# 更新所有套件（謹慎使用）
pip list --outdated
pip install --upgrade <package-name>
```

### 添加新依賴

```bash
# 1. 啟動虛擬環境
source venv/bin/activate

# 2. 安裝新套件
pip install <new-package>

# 3. 更新 requirements 文件
pip freeze > requirements_mac_new.txt

# 4. 手動合併到 requirements_mac.txt（保留註解和格式）
```

### 重建虛擬環境

如果環境損壞或需要清理：

```bash
# 1. 退出虛擬環境
deactivate

# 2. 刪除虛擬環境
rm -rf venv

# 3. 重新創建
python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements_mac.txt
```

### 導出環境

```bash
# 導出當前環境的所有套件
pip freeze > requirements_current.txt

# 查看差異
diff requirements_mac.txt requirements_current.txt
```

---

## 🔧 故障排除

### 問題 1: `command not found: python3.12`

**原因**: 系統沒有安裝 Python 3.12

**解決方案**:
```bash
# macOS (使用 Homebrew)
brew install python@3.12

# 驗證安裝
python3.12 --version
```

### 問題 2: `ModuleNotFoundError` 即使已安裝套件

**檢查步驟**:
1. 確認虛擬環境已啟動: `which python` 應該顯示 `./venv/bin/python`
2. 確認套件已安裝在虛擬環境: `pip list | grep <package>`
3. 嘗試重新安裝: `pip install --force-reinstall <package>`

### 問題 3: 安裝套件時權限錯誤

**原因**: 虛擬環境損壞或權限問題

**解決方案**:
```bash
# 確保虛擬環境目錄有寫入權限
ls -la venv/

# 如果權限錯誤，重建虛擬環境
rm -rf venv
python3.12 -m venv venv
```

### 問題 4: pip 快取警告

```
WARNING: The directory '/Users/xxx/Library/Caches/pip' is not writable
```

**解決方案**: 這是警告，不影響安裝。如果想消除：
```bash
# 修復權限
chmod -R u+w ~/Library/Caches/pip

# 或設置臨時快取目錄
export PIP_CACHE_DIR=/tmp/pip-cache
```

---

## 📊 環境信息

### 已安裝的主要套件

| 套件 | 版本 | 用途 |
|------|------|------|
| Flask | 3.1.0 | Web 框架 |
| autogen | 0.9.2 | 多代理系統 |
| sentence-transformers | 4.1.0 | 語義嵌入 |
| faiss-cpu | 1.11.0 | 向量搜索 |
| spacy | 3.8.5 | NLP 處理 |
| pandas | 2.2.3 | 數據分析 |
| numpy | 2.2.4 | 數值計算 |
| chromadb | 1.0.12 | 向量資料庫 |
| openpyxl | 3.1.5 | Excel 處理 |
| torch | 2.6.0 | 深度學習 |

### 虛擬環境結構

```
venv/
├── bin/              # 可執行文件（python, pip 等）
│   ├── python       # Python 解釋器
│   ├── pip          # 套件管理器
│   └── activate     # 啟動腳本
├── include/         # C 頭文件
├── lib/             # Python 庫和已安裝套件
│   └── python3.12/
│       └── site-packages/  # 所有已安裝套件
└── pyvenv.cfg       # 虛擬環境配置
```

---

## 📝 最佳實踐

### 1. 始終使用虛擬環境

```bash
# ✅ 正確
source venv/bin/activate
python run_analysis.py

# ❌ 錯誤（使用系統 Python）
python run_analysis.py
```

### 2. 在啟動腳本中自動啟動

創建啟動腳本 `start.sh`:
```bash
#!/bin/bash
source venv/bin/activate
python run_analysis.py
```

使用:
```bash
chmod +x start.sh
./start.sh
```

### 3. 定期更新依賴

```bash
# 每月檢查一次
source venv/bin/activate
pip list --outdated
```

### 4. 使用別名簡化操作

在 `~/.zshrc` 或 `~/.bashrc` 添加:
```bash
alias vact='source venv/bin/activate'
alias vdeact='deactivate'
```

使用:
```bash
vact      # 啟動虛擬環境
vdeact    # 退出虛擬環境
```

---

## 🔗 相關文檔

- **項目文檔**: `CLAUDE.md`
- **依賴清單**: `requirements_mac.txt` (macOS)
- **原始依賴**: `requirements.txt` (UTF-16, 包含 Windows 套件)
- **安裝報告**: `docs/schedule-mustupdate/report/2025-11-05-Phase2A-Functional-Verification-REP.md`

---

## ⚙️ 技術細節

### requirements_mac.txt 創建過程

```python
import codecs

# 讀取 UTF-16 編碼的 requirements.txt
with codecs.open('requirements.txt', 'r', encoding='utf-16') as f:
    lines = f.readlines()

# 過濾掉 Windows 專用套件
filtered_lines = [line for line in lines if 'pywin32' not in line.lower()]

# 寫入 UTF-8 編碼的新文件
with open('requirements_mac.txt', 'w', encoding='utf-8') as f:
    f.writelines(filtered_lines)
```

### 已過濾的 Windows 專用套件

- `pywin32==310` - Windows COM 自動化
- `pyinstaller-hooks-contrib` 中的 Windows 特定鉤子（保留，跨平台）

---

**最後更新**: 2025-11-05
**維護者**: Claude Code
**Python 版本**: 3.12.7
**狀態**: ✅ 已驗證並可用
