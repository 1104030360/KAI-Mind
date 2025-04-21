#!/bin/bash
set -e

# ============================================================
# KAI Mind Docker Entrypoint
# Initializes the environment and starts the application
# ============================================================

echo "🚀 KAI Mind 容器啟動中..."
echo "   版本: Docker Container"
echo "   時間: $(date '+%Y-%m-%d %H:%M:%S')"

# === Check Required Environment Variables ===
if [ -z "$SECRET_KEY" ] || [ "$SECRET_KEY" = "change-me" ] || [ "$SECRET_KEY" = "your-secure-random-key-here-change-me" ]; then
    echo "⚠️  警告：SECRET_KEY 未設定或使用預設值"
    echo "   正式環境請務必設定安全的隨機金鑰！"
    echo "   可使用以下指令產生："
    echo "   python -c \"import secrets; print(secrets.token_hex(32))\""
fi

# === Ensure Directory Structure ===
echo "📁 檢查目錄結構..."
mkdir -p \
    uploads \
    excel_result_Clustered \
    excel_result_Unclustered \
    cache \
    chat_history \
    backup \
    config \
    logs \
    data/sentences \
    StorageAddress \
    persistent_data \
    external_sync 2>/dev/null || true  # Optional external sync mount point

# === Setup Data File Symlinks for Persistence ===
# This allows mounting a single volume to /app/persistent_data
# while keeping the app's expected file locations intact
echo "🔗 設定資料檔案符號連結..."

# Database file
if [ -f "persistent_data/resultDB.db" ] && [ ! -L "resultDB.db" ]; then
    # Volume has existing data, remove local file and create symlink
    rm -f resultDB.db
    ln -sf persistent_data/resultDB.db resultDB.db
    echo "   ✓ resultDB.db -> persistent_data/"
elif [ ! -e "resultDB.db" ] && [ ! -L "resultDB.db" ]; then
    # No local file, create symlink (file will be created on first use)
    ln -sf persistent_data/resultDB.db resultDB.db
    echo "   ✓ resultDB.db -> persistent_data/ (new)"
fi

# FAISS index
if [ -f "persistent_data/kb_index.faiss" ] && [ ! -L "kb_index.faiss" ]; then
    rm -f kb_index.faiss
    ln -sf persistent_data/kb_index.faiss kb_index.faiss
    echo "   ✓ kb_index.faiss -> persistent_data/"
elif [ ! -e "kb_index.faiss" ] && [ ! -L "kb_index.faiss" ]; then
    ln -sf persistent_data/kb_index.faiss kb_index.faiss
    echo "   ✓ kb_index.faiss -> persistent_data/ (new)"
fi

# FAISS texts
if [ -f "persistent_data/kb_texts.pkl" ] && [ ! -L "kb_texts.pkl" ]; then
    rm -f kb_texts.pkl
    ln -sf persistent_data/kb_texts.pkl kb_texts.pkl
    echo "   ✓ kb_texts.pkl -> persistent_data/"
elif [ ! -e "kb_texts.pkl" ] && [ ! -L "kb_texts.pkl" ]; then
    ln -sf persistent_data/kb_texts.pkl kb_texts.pkl
    echo "   ✓ kb_texts.pkl -> persistent_data/ (new)"
fi

# FAISS metadata
if [ -f "persistent_data/kb_metadata.json" ] && [ ! -L "kb_metadata.json" ]; then
    rm -f kb_metadata.json
    ln -sf persistent_data/kb_metadata.json kb_metadata.json
    echo "   ✓ kb_metadata.json -> persistent_data/"
elif [ ! -e "kb_metadata.json" ] && [ ! -L "kb_metadata.json" ]; then
    ln -sf persistent_data/kb_metadata.json kb_metadata.json
    echo "   ✓ kb_metadata.json -> persistent_data/ (new)"
fi

# === Initialize Default Configuration Files ===
# risk_weights.json - Component and overall risk weights (grouped format)
if [ ! -f "config/risk_weights.json" ]; then
    echo "📝 建立預設 config/risk_weights.json..."
    cat > config/risk_weights.json << 'EOF'
{
  "severity": {
    "keyword": 5,
    "multi_user": 3,
    "escalation": 2
  },
  "frequency": {
    "component_freq": 5,
    "entity_freq": 3,
    "time_cluster": 2
  }
}
EOF
fi

# weight_config.json - Legacy weight configuration
if [ ! -f "config/weight_config.json" ]; then
    echo "📝 建立預設 config/weight_config.json..."
    cat > config/weight_config.json << 'EOF'
{
    "severityWeight": 0.6,
    "frequencyWeight": 0.4,
    "total": 1.0
}
EOF
fi

# SyncAddress.json - Storage sync path
if [ ! -f "StorageAddress/SyncAddress.json" ]; then
    echo "📝 建立預設 StorageAddress/SyncAddress.json..."
    cat > StorageAddress/SyncAddress.json << 'EOF'
{
    "path": ""
}
EOF
fi

# high_risk.json - High risk keywords
if [ ! -f "data/sentences/high_risk.json" ]; then
    echo "📝 建立預設 data/sentences/high_risk.json..."
    cat > data/sentences/high_risk.json << 'EOF'
{
    "sentences": [
        "fire",
        "electrical",
        "safety",
        "emergency",
        "hazard"
    ]
}
EOF
fi

# escalate.json - Escalation keywords
if [ ! -f "data/sentences/escalate.json" ]; then
    echo "📝 建立預設 data/sentences/escalate.json..."
    cat > data/sentences/escalate.json << 'EOF'
{
    "sentences": [
        "urgent",
        "critical",
        "escalate",
        "immediate"
    ]
}
EOF
fi

# multi_user.json - Multi-user impact keywords
if [ ! -f "data/sentences/multi_user.json" ]; then
    echo "📝 建立預設 data/sentences/multi_user.json..."
    cat > data/sentences/multi_user.json << 'EOF'
{
    "sentences": [
        "multiple users",
        "entire department",
        "company-wide",
        "all staff"
    ]
}
EOF
fi

# === Clean Up Stale Lock Files ===
if [ -f "kb_building.lock" ]; then
    echo "🔓 移除舊的 kb_building.lock 檔案..."
    rm -f kb_building.lock
fi

# === Clear Cache Directory (by design) ===
echo "🧹 清空語意快取目錄..."
rm -rf cache/*

# === Display Configuration ===
echo ""
echo "📋 環境設定:"
echo "   FLASK_ENV: ${FLASK_ENV:-development}"
echo "   OLLAMA_CLOUD_BASE_URL: ${OLLAMA_CLOUD_BASE_URL:-未設定}"
echo "   OLLAMA_LOCAL_BASE_URL: ${OLLAMA_LOCAL_BASE_URL:-http://127.0.0.1:11434}"
echo "   OLLAMA_DEFAULT_MODEL: ${OLLAMA_DEFAULT_MODEL:-未設定}"
echo ""

echo "✅ 初始化完成，啟動應用程式..."
echo "=================================================="

# Execute the main command (CMD from Dockerfile or override)
exec "$@"
