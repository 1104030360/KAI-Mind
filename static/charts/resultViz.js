window.renderAllCharts = function () {
    // 針對新的 HTML 結構，我們直接抓取 card-visual-area
    const containers = document.querySelectorAll('.card-visual-area');

    containers.forEach(container => {
        // 1. 讀取數據 (保持原本邏輯)
        const severityRaw = parseFloat(container.getAttribute('data-severity')) || 0;
        const frequencyRaw = parseFloat(container.getAttribute('data-frequency')) || 0;
        const impactRaw = parseFloat(container.getAttribute('data-impact')) || 0;

        // 正規化 (保持原本邏輯)
        const severity = (severityRaw / 10).toFixed(2);
        const frequency = (frequencyRaw / 20).toFixed(2);
        const impact = (impactRaw / 30).toFixed(2);

        // 清空容器
        container.innerHTML = '';

        // 2. 創建 Canvas
        const canvas = document.createElement('canvas');
        // 這裡不需要寫死 width/height，讓 CSS 控制 RWD，Chart.js 會自動適應
        container.appendChild(canvas);

        // 3. 建立漸層 (Design Touch: 讓圖表看起來有質感)
        const ctx = canvas.getContext('2d');
        // 建立一個從上到下的漸層
        const gradientFill = ctx.createLinearGradient(0, 0, 0, 400);
        // 顏色建議：使用你的主色調 (Blue) 但帶有透明度變化
        gradientFill.addColorStop(0, 'rgba(0, 122, 255, 0.2)');   // 上方較深
        gradientFill.addColorStop(1, 'rgba(0, 122, 255, 0.02)');  // 下方幾乎透明

        // 邊框漸層 (可選，讓線條更有光澤)
        const gradientBorder = ctx.createLinearGradient(0, 0, 0, 400);
        gradientBorder.addColorStop(0, '#007AFF');
        gradientBorder.addColorStop(1, '#5856D6'); // Blue to Purple

        new Chart(canvas, {
            type: 'radar',
            data: {
                labels: ['嚴重性\nSeverity', '頻率\nFrequency', '影響度\nImpact'], // 雙語標籤，換行顯示
                datasets: [{
                    label: '風險評分',
                    data: [severity, frequency, impact],
                    fill: true,
                    backgroundColor: gradientFill,
                    borderColor: gradientBorder,
                    borderWidth: 2,
                    // 關鍵：加上貝茲曲線張力，讓三角形變成圓潤的有機形狀 (Organic Shape)
                    tension: 0.3,
                    // 點的樣式
                    pointBackgroundColor: '#ffffff',
                    pointBorderColor: '#007AFF',
                    pointBorderWidth: 2,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                layout: {
                    padding: 10
                },
                scales: {
                    r: {
                        min: 0,
                        max: 1,
                        beginAtZero: true,
                        // 網格設定
                        grid: {
                            color: 'rgba(0, 0, 0, 0.05)', // 極淡的灰色
                            circular: true, // 關鍵：改成圓形網格，更有雷達感
                        },
                        angleLines: {
                            display: true,
                            color: 'rgba(0, 0, 0, 0.05)',
                            borderDash: [4, 4] // 虛線放射線
                        },
                        // 刻度數字 (通常太亂，建議隱藏)
                        ticks: {
                            display: false,
                            maxTicksLimit: 5
                        },
                        // 標籤文字 (Severity 等)
                        pointLabels: {
                            color: '#8E8E93', // iOS Secondary Label
                            font: {
                                family: "-apple-system, BlinkMacSystemFont, sans-serif",
                                size: 11,
                                weight: '600'
                            },
                            backdropColor: 'transparent' // 移除標籤背景色
                        }
                    }
                },
                plugins: {
                    legend: { display: false }, // 只有一個 dataset，不需要 legend
                    tooltip: {
                        backgroundColor: 'rgba(28, 28, 30, 0.9)', // iOS System Gray 6 Dark
                        titleColor: '#fff',
                        bodyColor: '#E5E5EA',
                        padding: 10,
                        cornerRadius: 8,
                        displayColors: false, // 不顯示小色塊
                        callbacks: {
                            label: function (context) {
                                return `分數: ${context.raw}`;
                            }
                        }
                    },
                    title: {
                        display: false,
                    }
                }
            }
        });
    });
};
