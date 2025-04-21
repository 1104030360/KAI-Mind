@echo off
setlocal
cd /d %~dp0
chcp 65001 >nul
title KAI Mind 系統安裝器

REM 檢查 Python 是否存在
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo 尚未安裝 Python，開始自動安裝 Python 3.12...

    set PYTHON_INSTALLER=python-3.12.10-amd64.exe
    set PYTHON_URL=https://www.python.org/ftp/python/3.12.10/%PYTHON_INSTALLER%

    echo 正在下載 Python 安裝程式...
    powershell -Command "Invoke-WebRequest -Uri '%PYTHON_URL%' -OutFile '%PYTHON_INSTALLER%'"

    echo 開始靜默安裝 Python（將加入系統路徑）...
    %PYTHON_INSTALLER% /quiet InstallAllUsers=1 PrependPath=1 Include_test=0

    echo 移除安裝檔案...
    del %PYTHON_INSTALLER%

    echo 重新啟動安裝流程...
    call "%~f0"
    exit /b
)

REM 顯示使用的 Python 位置
echo ✅ 偵測到 Python 路徑如下：
where python

REM 刪除舊虛擬環境（避免衝突）
if exist InternEnv (
    echo 🧹 移除舊虛擬環境...
    rmdir /s /q InternEnv
)

REM 建立虛擬環境
echo 建立虛擬環境...
python -m venv InternEnv || (
    color 0C
    echo ❌ 建立虛擬環境失敗
    pause
    exit /b
)

REM 使用虛擬環境安裝依賴
echo 📦 安裝依賴套件中...
InternEnv\Scripts\python.exe -m pip install --upgrade pip
InternEnv\Scripts\python.exe -m pip install -r "%~dp0requirements.txt" || (
    color 0C
    echo ❌ 套件安裝失敗，請確認 requirements.txt 是否正確
    pause
    exit /b
)

REM 第二次補安裝，確保所有套件都安裝完成
echo 📦 第二次補安裝依賴套件（預防第一次安裝失敗或缺包）...
InternEnv\Scripts\python.exe -m pip install -r "%~dp0requirements.txt"

REM 啟動主程式
echo 🚀 啟動主程式...
InternEnv\Scripts\python.exe Analysis.py

echo.
echo ✅ 安裝完成，系統已啟動！
pause
