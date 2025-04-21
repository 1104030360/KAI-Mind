#!/bin/bash

# KAI Mind - 虛擬環境啟動腳本
# 創建日期: 2025-11-05

echo "========================================="
echo " KAI Mind - 虛擬環境啟動"
echo "========================================="
echo ""

# 檢查虛擬環境是否存在
if [ ! -d "venv" ]; then
    echo "❌ 錯誤: 虛擬環境不存在"
    echo ""
    echo "請先創建虛擬環境:"
    echo "  python3.12 -m venv venv"
    echo "  source venv/bin/activate"
    echo "  pip install -r requirements_mac.txt"
    echo ""
    echo "或查看 VENV_SETUP.md 獲取詳細指南"
    exit 1
fi

# 啟動虛擬環境
echo "✅ 啟動虛擬環境..."
source venv/bin/activate

# 驗證 Python 版本
PYTHON_VERSION=$(python --version)
echo "✅ Python 版本: $PYTHON_VERSION"

# 顯示狀態
echo "✅ 虛擬環境已啟動"
echo ""
echo "========================================="
echo " 可用命令:"
echo "========================================="
echo "  python run_analysis.py    - 啟動應用（推薦）"
echo "  python Analysis.py        - 直接啟動 Flask"
echo "  python build_kb.py        - 重建知識庫"
echo "  deactivate                - 退出虛擬環境"
echo ""
echo "========================================="
echo ""

# 詢問是否啟動應用
read -p "是否現在啟動應用? [y/N] " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🚀 啟動 KAI Mind..."
    echo ""
    python run_analysis.py
else
    echo "💡 提示: 虛擬環境已啟動，您現在可以執行任何 Python 命令"
    echo "💡 執行 'deactivate' 可以退出虛擬環境"

    # 保持在虛擬環境中
    exec $SHELL
fi
