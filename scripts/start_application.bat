@echo off
@chcp 65001 >nul
cd /d %~dp0
color 0A
title ☁ Microsoft Analytics 啟動器

echo.
echo ╔══════════════════════════════════════════════╗
echo ║      Microsoft Analytics 系統啟動中...       ║
echo ╚══════════════════════════════════════════════╝
echo.

:: ⏳ 顯示 loading 提示視窗（5 秒自動關閉）
start powershell -NoLogo -WindowStyle Hidden -Command ^
  "Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('系統正在啟動中，請稍候...','🚀 Microsoft Analytics',0,64)"

:: 🐍 檢查虛擬環境是否存在
if not exist "%~dp0InternEnv\Scripts\activate.bat" (
    echo.
    echo ❌ 無法啟動：找不到虛擬環境！
    echo 🔎 請先執行安裝腳本建立 InternEnv
    echo.
    pause
    exit /b
)

:: 🚀 啟用虛擬環境
call "%~dp0InternEnv\Scripts\activate.bat"

:: 🏃‍♂️ 啟動 Flask 主程式
echo.
echo 🔄 啟動 Flask 主程式中，請稍候...
python Analysis.py

echo.
echo ✅ 系統已啟動，請稍候瀏覽器開啟頁面。
echo 🔗 預設網址： http://127.0.0.1:5000
echo.
pause
