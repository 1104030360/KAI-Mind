let currentStart = 0;
const limit = 20;
let allLoaded = false;
const container = document.getElementById('resultCards');
const API_BASE = '/api/v2';
const apiUrl = (path) => `${API_BASE}${path}`;

function riskLevelToClass(level) {
    switch(level) {
        case '極高風險': return 'risk-critical';  // Phase 3: New CRITICAL level
        case '高風險': return 'risk-high';
        case '中風險': return 'risk-medium';
        case '低風險': return 'risk-low';
        case '忽略': default: return 'risk-low';
    }
}
async function loadNextBatch(weights, filterStartDate) {
    try {
        if (allLoaded) return;

        const loadMoreBtn = document.getElementById('loadMoreBtn');
        loadMoreBtn.disabled = true;
        loadMoreBtn.innerText = '載入中...';

        let rangeDays = localStorage.getItem('filter-days') || '0';

        const res = await fetch(`${apiUrl('/get-results')}?start=${currentStart}&limit=${limit}&days=${rangeDays}`);
        const resultJson = await res.json();
        const newData = resultJson.data;

        if (!newData || newData.length === 0) {
            allLoaded = true;
            loadMoreBtn.innerText = '已載入全部資料';
            return;
        }

        newData.forEach(row => renderCard(row, weights, filterStartDate));
        currentStart += limit;

        loadMoreBtn.disabled = false;
        loadMoreBtn.innerText = '載入更多';

        // 進度條動畫與圖表渲染
        Promise.resolve().then(() => {
            if (typeof window.renderAllCharts === 'function') {
                window.renderAllCharts();
            }

            document.querySelectorAll('.progress-wrapper').forEach(wrapper => {
                const bar = wrapper.querySelector('.progress-bar');
                const percentLabel = wrapper.querySelector('.progress-percent');

                const value = parseFloat(bar.getAttribute('value')) || 0;
                const max = parseFloat(bar.getAttribute('max')) || 100;

                // 重置
                bar.value = 0;
                percentLabel.textContent = `0%`;

                setTimeout(() => {
                    bar.value = value;

                    const finalPercent = Math.round((value / max) * 100);

                    let currentPercent = 0;
                    const duration = 1000;
                    const startTime = performance.now();

                    function animatePercent(time) {
                        const elapsed = time - startTime;
                        const progress = Math.min(elapsed / duration, 1);
                        currentPercent = Math.floor(finalPercent * progress);

                        percentLabel.textContent = `${currentPercent}%`;

                        if (progress < 1) {
                            requestAnimationFrame(animatePercent);
                        } else {
                            percentLabel.textContent = `${finalPercent}%`;
                        }
                    }

                    requestAnimationFrame(animatePercent);

                    // 顏色
                    let bg = '';
                    let textColor = '';

                    if (finalPercent < 35) {
                        bg = 'linear-gradient(90deg, #6ee7b7, #3bceac)';
                        textColor = '#4caf50';
                    } else if (finalPercent < 70) {
                        bg = 'linear-gradient(90deg, #ffe57f, #ffca28)';
                        textColor = '#f9a825';
                    } else {
                        bg = 'linear-gradient(90deg, #ff8a80, #e53935)';
                        textColor = '#e53935';
                    }

                    bar.style.setProperty('--progress-color', bg);
                    percentLabel.style.color = textColor;
                }, 300);
            });
        });

    } catch (err) {
        console.error('無法取得結果：', err);
        container.innerHTML = '<p style="color:red;">無法載入分析結果。</p>';
        const filterLoading = document.getElementById('filterLoading');
        if (filterLoading) filterLoading.style.display = 'none';
    } finally {
        const filterLoading = document.getElementById('filterLoading');
        if (filterLoading) filterLoading.style.display = 'none';
    }
}


window.addEventListener('DOMContentLoaded', async () => {
        if (!container) return;
        
        const sidebarToggle = document.getElementById('sidebarToggle');
        if (sidebarToggle) {
            sidebarToggle.textContent = document.body.classList.contains('sidebar-collapsed') ? '→' : '←';
        }

    // ===== 動態載入分析結果卡片 =====
        document.getElementById('filterLoading').style.display = 'flex';
        container.innerHTML = ''; // 清除原卡片
        // 這裡只抓一筆分析，拿 weights
        const res = await fetch(`${apiUrl('/get-results')}?start=0&limit=1`);
        const resultJson = await res.json();
        const data = resultJson.data;
        const weights = resultJson.weights || {};
        const filterRange = document.getElementById('filterRange');
        let rangeDays = localStorage.getItem('filter-days');
        if (rangeDays === null) rangeDays = '0'; // 預設值
        if (filterRange) {
            filterRange.value = rangeDays;
            filterRange.addEventListener('change', () => {
                const val = filterRange.value;
                    if (val === 'all') {
                        localStorage.setItem('filter-days', val);
                    } 
                    else {
                        localStorage.setItem('filter-days', val);}
                    location.reload();
                });
            }

            let filterStartDate = null;
            if (rangeDays !== 'all') {
                const now = new Date();
                if (rangeDays === '0') {
                        // 只顯示今天（00:00 起）
                    filterStartDate = new Date(now.getFullYear(), now.getMonth(), now.getDate());
                    } else {
                        const days = parseInt(rangeDays);
                        if (!isNaN(days)) {
                            filterStartDate = new Date(now.getTime() - days * 24 * 60 * 60 * 1000);
                        }
                    }
                }

// ===== ★ 分批載入的核心改法（這一行替代 data.forEach...） =====
await loadNextBatch(weights, filterStartDate);

// ===== （載入更多按鈕要在後面加事件） =====
document.getElementById('loadMoreBtn').addEventListener('click', () => {
        loadNextBatch(weights, filterStartDate);
});

document.getElementById('filterLoading').style.display = 'none';

const filterInput = document.getElementById('filterInput');
const clearBtn = document.getElementById('clearFilterBtn');
if (clearBtn) {
    clearBtn.addEventListener('click', () => {
        // 清除日期篩選器的值
        if (filterInput) filterInput.value = '';
        // 清除天數篩選器的值（重設為預設值 "0" = 今天）
        if (filterRange) filterRange.value = '0';
        // 清除 localStorage 中的天數篩選器值
        localStorage.removeItem('filter-days');
        location.reload();
    });
}

});


function renderCard(row, weights, filterStartDate) {
    if (!row.analysisTime || isNaN(Date.parse(row.analysisTime))) return;
    const rowDate = new Date(row.analysisTime);
    if (filterStartDate && rowDate < filterStartDate) return;

    const weightObj = row.weights ?? {};

    // Phase 3: Use new fields with fallback to legacy fields
    const severityRaw = row.severityScore;
    const frequencyRaw = row.frequencyScore;
    // Use final_score if available, fallback to impactScore
    const impactRaw = row.final_score ?? row.impactScore;
    // Use risk_level_cn if available, fallback to riskLevel
    const riskLevelDisplay = row.risk_level_cn ?? row.riskLevel;

    // ✅ 正規化
    const severityNorm = (severityRaw / 10).toFixed(2);
    const frequencyNorm = (frequencyRaw / 20).toFixed(2);
    // For new algorithm, final_score is 0-100 scale; for legacy, impactScore needs /30
    const impactNorm = row.final_score !== undefined
        ? (row.final_score / 100).toFixed(2)
        : (impactRaw / 30).toFixed(2);

    const cardRow = document.createElement('div');
    cardRow.className = 'card-row';

    // --- 1. 左側資訊卡 ---
    const infoCard = document.createElement('div');
    infoCard.className = 'card-info';
    infoCard.innerHTML = `
        <div class="card-header">
            <h3>Incident: ${row.id}</h3>
        </div>

        <div class="card-grid">
            <div class="progress-block">
                <strong>Config Item</strong>
                <span class="config-item-value">${row.component || '—'}</span>
            </div>

            <div class="progress-block">
                <strong>Severity <span class="score-max">(0–1)</span></strong>
                <span class="score-value">${severityNorm}</span>
                <div class="progress-wrapper">
                    <progress class="progress-bar" value="${severityNorm}" max="1" data-type="severity"></progress>
                    <span class="progress-percent">${(severityNorm * 100).toFixed(0)}%</span>
                </div>
            </div>

            <div class="progress-block">
                <strong>Frequency <span class="score-max">(0–1)</span></strong>
                <span class="score-value">${frequencyNorm}</span>
                <div class="progress-wrapper">
                    <progress class="progress-bar" value="${frequencyNorm}" max="1" data-type="frequency"></progress>
                    <span class="progress-percent">${(frequencyNorm * 100).toFixed(0)}%</span>
                </div>
            </div>

            <div class="progress-block">
                <strong>Impact <span class="score-max">(0–1)</span></strong>
                <span class="score-value">${impactNorm}</span>
                <div class="progress-wrapper">
                    <progress class="progress-bar" value="${impactNorm}" max="1" data-type="impact"></progress>
                    <span class="progress-percent">${(impactNorm * 100).toFixed(0)}%</span>
                </div>
            </div>
        </div>

        <div class="text-content-wrapper">
            <div class="text-content-block">
                <span class="text-label">Problem</span>
                <span class="text-value">${row.problem || '—'}</span>
            </div>
            <div class="text-content-block">
                <span class="text-label">Solution</span>
                <span class="text-value">${row.solution || '—'}</span>
            </div>
            <div class="text-content-block">
                 <span class="text-label">Risk Level</span>
                 <span class="badge ${riskLevelToClass(riskLevelDisplay)}">${riskLevelDisplay}</span>
            </div>
        </div>

        <div class="meta-tags-container">
            <span class="meta-tag location">
                <i class="fas fa-map-marker-alt"></i>
                ${row.location || '—'}
            </span>
            <span class="meta-tag time">
                <i class="fas fa-calendar-alt"></i>
                ${row.analysisTime || '—'}
            </span>
        </div>

        <div class="weights-summary">
            <details>
                <summary>查看使用的權重設定</summary>
                <div class="weight-grid">
                    <div><strong>高風險語意：</strong> ${weightObj.keyword ?? '—'}</div>
                    <div><strong>多人受影響：</strong> ${weightObj.multi_user ?? '—'}</div>
                    <div><strong>升級處理：</strong> ${weightObj.escalation ?? '—'}</div>
                    <div><strong>元件頻率：</strong> ${weightObj.component_freq ?? '—'}</div>
                    <div><strong>實體頻率：</strong> ${weightObj.entity_freq ?? '—'}</div>
                    <div><strong>群聚事件：</strong> ${weightObj.time_cluster ?? '—'}</div>
                </div>
            </details>
        </div>
    `;

    // --- 2. 右側圖表區 ---
    const chartWrapper = document.createElement('div');
    chartWrapper.className = 'card-chart-wrapper';
    chartWrapper.innerHTML = `
        <h4>視覺化分析</h4>
        <div class="card-visual-area"
            data-severity="${row.severityScore}"
            data-frequency="${row.frequencyScore}"
            data-impact="${row.impactScore}">
        </div>
    `;

    // 組裝
    cardRow.appendChild(infoCard);
    cardRow.appendChild(chartWrapper);
    container.appendChild(cardRow);
}

// 定義函數：切換側邊欄的顯示狀態
function toggleSidebar() {
    // 切換側邊欄的樣式
    document.body.classList.toggle('sidebar-collapsed');
    // 獲取側邊欄切換按鈕元素
    const toggleBtn = document.getElementById('sidebarToggle');
    if (!toggleBtn) return;
    toggleBtn.textContent = document.body.classList.contains('sidebar-collapsed') ? '→' : '←';
}

// 定義函數：平滑滾動到指定的元素
function navigateTo(id) {
    // 獲取目標元素
    const target = document.getElementById(id);
    if (target) {
        // 滾動到目標元素，並啟用平滑滾動效果
        target.scrollIntoView({ behavior: 'smooth' });
    }
}

// 定義函數：導航到指定的頁面
function navigateTo1(page) {
    const routes = {
        upload: "/",
        result: "/result",
        history: "/history",
        cluster: "/generate_cluster",
        manual: "/manual_input",
        gpt_prompt: "/system_settings",  // Redirected to unified settings page
        chat: "/chat"
    };
    window.location.href = routes[page] || "/";
}
