let currentPage = 1;         // 現在在第幾頁
let pageSize = 9;            // 每頁幾筆（和 Bootstrap 卡片排法對齊）
let totalPages = 1;          // 全部有幾頁

const historyList = document.getElementById('historyList');
const noHistoryMsg = document.getElementById('no-history-msg');
const pageInfo = document.getElementById('pageInfo');
const prevPageBtn = document.getElementById('prevPageBtn');
const nextPageBtn = document.getElementById('nextPageBtn');
const API_BASE = '/api/v2';
const apiUrl = (path) => `${API_BASE}${path}`;


async function loadHistoryPage(page) {
    try {
        // 加上 page/pageSize 查詢參數
        const res = await fetch(`${apiUrl('/history-list')}?page=${page}&pageSize=${pageSize}`);
        const data = await res.json();
        const savedHistory = data.results || data.records || [];
        const total = data.total ?? savedHistory.length;

        // 算出總頁數
        totalPages = Math.ceil(total / pageSize);
        currentPage = page;

        // 顯示/隱藏「沒有紀錄」訊息
        noHistoryMsg.style.display = (savedHistory.length === 0) ? 'block' : 'none';

        // 清空原內容
        historyList.innerHTML = '';

        // 渲染這一頁所有紀錄
        // ✅ 修正欄位名稱對應：後端返回 file_name 和 created_at
        savedHistory.forEach(item => {
            // ✅ 安全處理時間格式，避免 "Invalid Date"
            const analysisTime = item.created_at || item.time || '';
            let displayTime = '未知時間';
            if (analysisTime) {
                const dateObj = new Date(analysisTime);
                if (!isNaN(dateObj.getTime())) {
                    displayTime = dateObj.toLocaleString("zh-TW", {
                        year: "numeric", month: "2-digit", day: "2-digit",
                        hour: "2-digit", minute: "2-digit"
                    });
                }
            }

            // ✅ 安全處理檔名
            const fileName = item.file_name || item.file || 'unknown';

            // ✅ 格式化摘要文字 (Phase 1: Summary Feature)
            let summaryText = '無摘要';
            const summary = item.summary;
            if (summary && typeof summary === 'object' && summary.total !== undefined) {
                // 永遠顯示所有類別
                summaryText = `${summary.total}筆資料：${summary.high_risk || 0}筆高風險、${summary.medium_risk || 0}筆中風險、${summary.low_risk || 0}筆低風險、${summary.ignore || 0}筆忽略`;
            }

            const card = document.createElement('article');
            card.className = "history-item";
            card.innerHTML = `
                <div class="history-card-top">
                    <div class="history-item-icon">
                        <i class="fas fa-file-excel"></i>
                    </div>
                    <div class="history-item-text">
                        <span class="history-item-label">分析檔案</span>
                        <h4 class="history-item-title"></h4>
                        <div class="history-item-meta">
                            <span class="meta-chip meta-time"><i class="far fa-clock"></i><span class="meta-text"></span></span>
                            <span class="meta-chip meta-uid"><i class="fas fa-hashtag"></i><span class="meta-text"></span></span>
                        </div>
                    </div>
                </div>
                <p class="history-item-summary"></p>
                <div class="history-item-actions">
                    <a href="${apiUrl('/get-json')}?uid=${item.uid}" class="btn-action" download="${item.uid}.json">
                        <i class="fas fa-file-code"></i> JSON
                    </a>
                    <a href="${apiUrl('/download-excel')}?uid=${item.uid}" class="btn-action" download>
                        <i class="fas fa-file-excel"></i> 分析結果
                    </a>
                    <a href="${apiUrl('/download-original')}?uid=${item.uid}" class="btn-action" download>
                        <i class="fas fa-download"></i> 原始檔
                    </a>
                </div>
            `;
            const titleEl = card.querySelector('.history-item-title');
            if (titleEl) {
                titleEl.textContent = fileName;
                titleEl.setAttribute('title', fileName);
            }
            const timeTextEl = card.querySelector('.meta-time .meta-text');
            if (timeTextEl) timeTextEl.textContent = displayTime;
            const uidTextEl = card.querySelector('.meta-uid .meta-text');
            if (uidTextEl) uidTextEl.textContent = item.uid || '未命名';
            const summaryEl = card.querySelector('.history-item-summary');
            if (summaryEl) summaryEl.textContent = summaryText;
            historyList.appendChild(card);
        });

        // 分頁資訊顯示
        if (pageInfo) {
            pageInfo.textContent = total > 0 ? `第 ${currentPage}/${totalPages} 頁 · ${total} 筆` : '尚無資料';
        }
        if (prevPageBtn) {
            prevPageBtn.disabled = (currentPage === 1);
        }
        if (nextPageBtn) {
            nextPageBtn.disabled = (currentPage === totalPages || totalPages === 0);
        }

    } catch (err) {
        alert("無法載入歷史紀錄，請稍後再試");
    }
}


if (prevPageBtn) {
    prevPageBtn.addEventListener('click', () => {
        if (currentPage > 1) loadHistoryPage(currentPage - 1);
    });
}
if (nextPageBtn) {
    nextPageBtn.addEventListener('click', () => {
        if (currentPage < totalPages) loadHistoryPage(currentPage + 1);
    });
}

/**
 * Check cloud sync connection status and update UI
 * Reads from API first, then falls back to StorageAddress/SyncAddress.json
 * (Ported from FrontEnd.js for consistency)
 */
async function updateCloudSyncStatus() {
    const spStatusDisplay = document.getElementById('spStatusDisplay');
    const spStatusText = document.getElementById('spStatusText');
    const spStatusDot = document.getElementById('spStatusDot');
    const spStatusTitle = document.getElementById('spStatusTitle');

    if (!spStatusDisplay) return;

    try {
        // Primary: API - 取得完整狀態包含 writable
        let path = '';
        let isWritable = false;
        try {
            const res = await fetch(apiUrl('/storage-address'));
            const data = await res.json();
            path = data.path || '';
            isWritable = data.writable === true;
        } catch { /* fallback below */ }

        // Fallback: direct SyncAddress.json if API empty/failed
        if (!path) {
            try {
                const resFile = await fetch('/StorageAddress/SyncAddress.json', { cache: 'no-store' });
                if (resFile.ok) {
                    const fileData = await resFile.json();
                    path = fileData.path || fileData.Path || '';
                    // 如果從檔案讀取，預設為未驗證
                    isWritable = false;
                }
            } catch { /* ignore */ }
        }

        // 判斷連接狀態：必須有路徑且可寫入
        const connected = Boolean(path && path.trim() && isWritable);

        // 更新狀態指示燈
        if (spStatusDot) {
            spStatusDot.classList.toggle('connected', connected);
            spStatusDot.classList.toggle('disconnected', !connected);
            spStatusDot.classList.toggle('pulse', connected);
        }

        // 更新狀態文字
        if (spStatusText) {
            if (connected) {
                spStatusText.textContent = '雲端同步已連動';
                spStatusText.classList.add('connected');
                spStatusText.classList.remove('disconnected');
            } else if (path && !isWritable) {
                spStatusText.textContent = '路徑無法寫入';
                spStatusText.classList.remove('connected');
                spStatusText.classList.add('disconnected');
            } else {
                spStatusText.textContent = '未設定同步路徑';
                spStatusText.classList.remove('connected');
                spStatusText.classList.add('disconnected');
            }
        }

        // 更新標題文字
        if (spStatusTitle) {
            if (connected) {
                spStatusTitle.textContent = '備份已連動雲端';
            } else if (path && !isWritable) {
                spStatusTitle.textContent = '同步路徑無法寫入';
            } else {
                spStatusTitle.textContent = '尚未設定同步路徑';
            }
        }
    } catch (error) {
        console.error('Failed to check cloud sync status:', error);
        if (spStatusDot) {
            spStatusDot.classList.remove('connected', 'pulse');
            spStatusDot.classList.add('disconnected');
        }
        if (spStatusText) {
            spStatusText.textContent = '狀態檢查失敗';
            spStatusText.classList.remove('connected');
            spStatusText.classList.add('disconnected');
        }
        if (spStatusTitle) {
            spStatusTitle.textContent = '無法檢查同步狀態';
        }
    }
}

window.addEventListener('DOMContentLoaded', async () => {
    loadHistoryPage(1);

    // 載入雲端同步連線狀態
    await updateCloudSyncStatus();

    const toggleBtn = document.getElementById('sidebarToggle');
    if (toggleBtn) {
        toggleBtn.textContent = document.body.classList.contains('sidebar-collapsed') ? '→' : '←';
    }
});

// 定義函數：切換側邊欄的顯示狀態
function toggleSidebar() {
    // 切換側邊欄的樣式
    document.body.classList.toggle('sidebar-collapsed');
    // 獲取側邊欄切換按鈕
    const toggleBtn = document.getElementById('sidebarToggle');
    // 根據側邊欄的狀態更新按鈕文字
    if (toggleBtn) {
        toggleBtn.textContent = document.body.classList.contains('sidebar-collapsed') ? '→' : '←';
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


// ============================================
// Clear Data Modal Handlers (Legacy handlers removed - now using Tree View Modal)
// ============================================



// Old clearAllBtn handler removed - now handled by clearAllOption in Modal

// ============================================
// Tree View Modal Functions
// ============================================

// State for tracking pending delete operation
let pendingDeleteType = null;
let pendingFolderKeys = [];

// State for tracking selected items (for selective deletion)
let selectedItems = new Set();

/**
 * Folder keys for each delete type
 */
const HISTORY_FOLDERS = ['json_data', 'excel_result_Unclustered', 'uploads'];
const ALL_FOLDERS = [
    'cache',
    'excel_result_Unclustered',
    'excel_result_Clustered',
    'json_data',
    'uploads',
    'backup',
    'chat_history',
    'category_memory',
    'cluster_excels',
    'clustered_details',
    'clustered_summaries',
    'clustered_root_files',
    'processed_files',
    // Phase 13 Fix: Use actual file names with extensions
    'kb_index.faiss',
    'kb_log.txt',
    'kb_metadata.json',
    'kb_texts.pkl',
    'resultDB.db',
    'IncidentAnalysisDB.db'
];

/**
 * Phase 13: Folder/file descriptions for user understanding
 * 显示在树状视图中，让用户知道每个项目的用途
 */
const ITEM_DESCRIPTIONS = {
    // 文件夹
    'cache':                    '語意快取（啟動時自動清空）',
    'excel_result_Unclustered': '未聚類的分析結果 Excel',
    'excel_result_Clustered':   '已聚類的分析結果 Excel',
    'json_data':                '⚠️ 單次分析的 JSON 結果（刪除時連動清除資料庫與 KB）',
    'uploads':                  '使用者上傳的原始檔案',
    'backup':                   'SQLite 資料庫備份',
    'chat_history':             'RAG 對話歷史記錄',
    'category_memory':          '分類記憶快取',
    'cluster_excels':           '聚類過程中的暫存檔',
    'clustered_details':        '聚類詳細資料',
    'clustered_summaries':      '聚類摘要資料',
    'clustered_root_files':     '聚類根目錄檔案',
    'processed_files':          '已處理檔案記錄',
    // 知識庫檔案
    'kb_index.faiss':           '⚠️ FAISS 向量索引（刪除後需重建 KB）',
    'kb_log.txt':               'KB 同步日誌',
    'kb_metadata.json':         '⚠️ KB 元資料（影響首頁「資料庫」計數）',
    'kb_texts.pkl':             '⚠️ KB 文本快取（刪除後需重建 KB）',
    // 資料庫檔案
    'resultDB.db':              '⚠️ 主資料庫（刪除後資料全部遺失）',
    'IncidentAnalysisDB.db':    '⚠️ 分析資料庫（刪除後資料全部遺失）'
};

/**
 * Render a single tree node with Linux tree-style characters and checkbox
 * @param {Object} node - Tree node data {name, type, children, expandable, size}
 * @param {string} prefix - Current line prefix for nested rendering
 * @param {boolean} isLast - Whether this is the last sibling
 * @param {string} folderKey - The folder key for API calls
 * @param {string} parentPath - Parent path for building full path
 * @returns {string} HTML string
 */
function renderTreeNode(node, prefix = '', isLast = true, folderKey = null, parentPath = '') {
    const isDir = node.type === 'directory';
    const branch = isLast ? '\u2514\u2500\u2500 ' : '\u251C\u2500\u2500 ';

    // Check if node is missing (doesn't exist in file system)
    const isMissing = node.missing === true;

    const icon = isDir ?
        `<i class="fas fa-folder tree-node-icon${isMissing ? ' missing' : ''}"></i>` :
        `<i class="fas fa-file tree-node-icon file${isMissing ? ' missing' : ''}"></i>`;

    // Build full path for this node
    const fullPath = parentPath ? `${parentPath}/${node.name}` : (node.path || node.name);

    // Only add to selectedItems if NOT missing (default: all existing items selected)
    if (!isMissing) {
        selectedItems.add(fullPath);
    }

    // Determine if expandable (has children or marked as expandable)
    const hasChildren = node.children && node.children.length > 0;
    const isExpandable = isDir && (hasChildren || node.expandable);

    // Caret for expandable directories
    const caret = isExpandable ?
        '<span class="tree-caret"><i class="fas fa-chevron-right"></i></span>' :
        '<span class="tree-caret-placeholder"></span>';

    // Size display for files
    const sizeText = !isDir && node.size !== undefined ?
        `<span class="tree-node-size">${formatFileSize(node.size)}</span>` : '';

    // Checkbox HTML - not checked by default if missing
    const checkedAttr = isMissing ? '' : 'checked';
    const disabledAttr = isMissing ? 'disabled' : '';
    const checkboxHtml = `
        <input type="checkbox"
               class="tree-checkbox${isMissing ? ' missing' : ''}"
               data-path="${escapeHtml(fullPath)}"
               data-type="${node.type}"
               data-missing="${isMissing}"
               ${checkedAttr}
               ${disabledAttr}
               onclick="event.stopPropagation();"
               onchange="handleCheckboxChange(this)">
    `;

    // Build the node HTML
    const nodeClass = isDir ? 'tree-node directory' : 'tree-node file';
    const missingClass = isMissing ? ' missing' : '';
    const expandableAttr = isExpandable ? 'data-expandable="true"' : '';
    const folderAttr = folderKey ? `data-folder-key="${folderKey}"` : '';
    const pathAttr = `data-path="${escapeHtml(fullPath)}"`;

    // Missing indicator text
    const missingIndicator = isMissing ? '<span class="tree-missing-badge">不存在</span>' : '';

    // Phase 13: Get description for this item (only for root-level items)
    const description = ITEM_DESCRIPTIONS[node.name] || '';
    const descriptionHtml = description ?
        `<span class="tree-node-desc">${escapeHtml(description)}</span>` : '';

    let html = `
        <div class="${nodeClass}${missingClass}" ${expandableAttr} ${folderAttr} ${pathAttr}>
            <div class="tree-node-content">
                <span class="tree-branch">${prefix}${branch}</span>
                ${checkboxHtml}
                ${caret}
                ${icon}
                <span class="tree-node-name${isMissing ? ' missing' : ''}">${escapeHtml(node.name)}</span>
                ${missingIndicator}
                ${sizeText}
            </div>
            ${descriptionHtml}
    `;

    // Render children if present
    if (hasChildren) {
        const childPrefix = prefix + (isLast ? '    ' : '\u2502   ');
        html += '<div class="tree-children">';
        node.children.forEach((child, index) => {
            const childIsLast = index === node.children.length - 1;
            html += renderTreeNode(child, childPrefix, childIsLast, null, fullPath);
        });
        html += '</div>';
    } else if (isExpandable) {
        // Placeholder for lazy-loaded children
        html += '<div class="tree-children collapsed" data-loaded="false"></div>';
    }

    html += '</div>';
    return html;
}

/**
 * Format file size to KB (unified display)
 * @param {number} bytes - File size in bytes
 * @returns {string} Formatted size in KB
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 KB';
    const kb = bytes / 1024;
    // 小於 0.1 KB 顯示為 0.1 KB（避免顯示 0 KB 但實際有內容）
    if (kb < 0.1 && bytes > 0) return '0.1 KB';
    return parseFloat(kb.toFixed(1)) + ' KB';
}

/**
 * Escape HTML special characters
 * @param {string} text - Text to escape
 * @returns {string} Escaped text
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============================================
// Checkbox Selection Functions
// ============================================

/**
 * Handle checkbox change event
 * @param {HTMLInputElement} checkbox - The checkbox element
 */
function handleCheckboxChange(checkbox) {
    const path = checkbox.dataset.path;
    const isDirectory = checkbox.dataset.type === 'directory';

    if (checkbox.checked) {
        selectedItems.add(path);
    } else {
        selectedItems.delete(path);
    }

    // If it's a directory, cascade to children
    if (isDirectory) {
        updateChildCheckboxes(checkbox, checkbox.checked);
    }

    // Update parent checkbox state
    updateParentCheckbox(checkbox);

    // Update delete button state
    updateDeleteButtonState();
}

/**
 * Update child checkboxes when parent is toggled
 * @param {HTMLInputElement} parentCheckbox - Parent checkbox
 * @param {boolean} isChecked - New checked state
 */
function updateChildCheckboxes(parentCheckbox, isChecked) {
    const parentNode = parentCheckbox.closest('.tree-node');
    if (!parentNode) return;

    const childrenContainer = parentNode.querySelector('.tree-children');
    if (!childrenContainer) return;

    const childCheckboxes = childrenContainer.querySelectorAll('.tree-checkbox');
    childCheckboxes.forEach(cb => {
        cb.checked = isChecked;
        const childPath = cb.dataset.path;
        if (isChecked) {
            selectedItems.add(childPath);
        } else {
            selectedItems.delete(childPath);
        }
    });
}

/**
 * Update parent checkbox based on children state
 * @param {HTMLInputElement} childCheckbox - Child checkbox that changed
 */
function updateParentCheckbox(childCheckbox) {
    const childNode = childCheckbox.closest('.tree-node');
    if (!childNode) return;

    const parentChildren = childNode.parentElement;
    if (!parentChildren || !parentChildren.classList.contains('tree-children')) return;

    const parentNode = parentChildren.closest('.tree-node');
    if (!parentNode) return;

    const parentCheckbox = parentNode.querySelector(':scope > .tree-node-content > .tree-checkbox');
    if (!parentCheckbox) return;

    // Check state of all sibling checkboxes
    const siblingCheckboxes = parentChildren.querySelectorAll(':scope > .tree-node > .tree-node-content > .tree-checkbox');
    const allChecked = Array.from(siblingCheckboxes).every(cb => cb.checked);
    const someChecked = Array.from(siblingCheckboxes).some(cb => cb.checked);

    parentCheckbox.checked = allChecked;
    parentCheckbox.indeterminate = !allChecked && someChecked;

    // Update selectedItems for parent
    const parentPath = parentCheckbox.dataset.path;
    if (allChecked) {
        selectedItems.add(parentPath);
    } else {
        selectedItems.delete(parentPath);
    }

    // Recursively update grandparent
    updateParentCheckbox(parentCheckbox);
}

/**
 * Update delete button state based on selection
 */
function updateDeleteButtonState() {
    const deleteBtn = document.getElementById('confirmTreeDeleteBtn');
    if (!deleteBtn) return;

    const count = selectedItems.size;
    if (count === 0) {
        deleteBtn.disabled = true;
        deleteBtn.innerHTML = '<i class="fas fa-trash-alt"></i> 請選擇項目';
    } else {
        deleteBtn.disabled = false;
        deleteBtn.innerHTML = `<i class="fas fa-trash-alt"></i> 刪除 ${count} 個項目`;
    }
}

/**
 * Select all items in the tree
 */
function selectAllItems() {
    const checkboxes = document.querySelectorAll('#folderTreeView .tree-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = true;
        cb.indeterminate = false;
        selectedItems.add(cb.dataset.path);
    });
    updateDeleteButtonState();
}

/**
 * Deselect all items in the tree
 */
function deselectAllItems() {
    const checkboxes = document.querySelectorAll('#folderTreeView .tree-checkbox');
    checkboxes.forEach(cb => {
        cb.checked = false;
        cb.indeterminate = false;
    });
    selectedItems.clear();
    updateDeleteButtonState();
}

/**
 * Load folder structures from API and render tree view
 * @param {string[]} folderKeys - Array of folder keys to load
 */
async function loadFolderTrees(folderKeys) {
    const container = document.getElementById('folderTreeView');
    if (!container) return;

    // Clear previous selections
    selectedItems.clear();

    // Show loading state
    container.innerHTML = `
        <div class="tree-loading">
            <i class="fas fa-spinner fa-spin"></i> 載入資料夾結構中...
        </div>
    `;

    try {
        // Fetch folder structures from API
        const res = await fetch(apiUrl('/folder-trees'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ folders: folderKeys })
        });

        const data = await res.json();

        if (!data.trees || data.trees.length === 0) {
            container.innerHTML = `
                <div class="tree-empty">
                    <i class="fas fa-folder-open"></i>
                    <span>沒有找到任何資料夾</span>
                </div>
            `;
            return;
        }

        // Render all trees
        let html = '<div class="tree-root">';
        data.trees.forEach((tree, index) => {
            const isLast = index === data.trees.length - 1;
            const folderKey = folderKeys[index] || tree.name;
            html += renderTreeNode(tree, '', isLast, folderKey);
        });
        html += '</div>';

        container.innerHTML = html;

        // Attach click handlers for expandable nodes
        attachTreeClickHandlers(container);

        // Update delete button to show count
        updateDeleteButtonState();

    } catch (err) {
        console.error('Failed to load folder trees:', err);
        container.innerHTML = `
            <div class="tree-error">
                <i class="fas fa-exclamation-circle"></i>
                <span>無法載入資料夾結構</span>
            </div>
        `;
    }
}

/**
 * Attach click handlers to expandable tree nodes
 * @param {HTMLElement} container - The tree view container
 */
function attachTreeClickHandlers(container) {
    container.querySelectorAll('.tree-node.directory[data-expandable="true"]').forEach(node => {
        const content = node.querySelector('.tree-node-content');
        if (!content) return;

        content.addEventListener('click', async function(e) {
            e.stopPropagation();

            const childrenContainer = node.querySelector('.tree-children');
            const caret = node.querySelector('.tree-caret');

            if (!childrenContainer) return;

            // Toggle expanded state
            const isExpanded = !childrenContainer.classList.contains('collapsed');

            if (isExpanded) {
                // Collapse
                childrenContainer.classList.add('collapsed');
                if (caret) caret.classList.remove('expanded');
            } else {
                // Expand
                childrenContainer.classList.remove('collapsed');
                if (caret) caret.classList.add('expanded');

                // Load children if not loaded yet
                if (childrenContainer.dataset.loaded === 'false') {
                    await loadChildNodes(node, childrenContainer);
                }
            }
        });
    });
}

/**
 * Load child nodes for a folder (lazy loading)
 * @param {HTMLElement} parentNode - The parent tree node
 * @param {HTMLElement} childrenContainer - Container for children
 */
async function loadChildNodes(parentNode, childrenContainer) {
    const folderKey = parentNode.dataset.folderKey;
    const path = parentNode.dataset.path;

    if (!folderKey && !path) return;

    // Show loading indicator
    childrenContainer.innerHTML = `
        <div class="tree-node-loading">
            <span class="tree-branch">    </span>
            <i class="fas fa-spinner fa-spin"></i>
            <span>載入中...</span>
        </div>
    `;

    try {
        // Use folder-tree-by-key for known keys, otherwise folder-tree for paths
        let url;
        if (folderKey) {
            url = apiUrl(`/folder-tree-by-key?key=${encodeURIComponent(folderKey)}&depth=2`);
        } else {
            url = apiUrl(`/folder-tree?folder=${encodeURIComponent(path)}&depth=2`);
        }

        const res = await fetch(url);
        const data = await res.json();

        if (data.children && data.children.length > 0) {
            // Get the current prefix from parent
            const parentBranch = parentNode.querySelector('.tree-branch');
            let prefix = '';
            if (parentBranch) {
                // Extract prefix from parent's branch text
                const branchText = parentBranch.textContent;
                const lastBranch = branchText.slice(-4);
                const basePre = branchText.slice(0, -4);
                prefix = basePre + (lastBranch.includes('\u2514') ? '    ' : '\u2502   ');
            }

            let html = '';
            data.children.forEach((child, index) => {
                const isLast = index === data.children.length - 1;
                child.path = `${path}/${child.name}`;
                html += renderTreeNode(child, prefix, isLast, null);
            });

            childrenContainer.innerHTML = html;
            childrenContainer.dataset.loaded = 'true';

            // Attach handlers to new nodes
            attachTreeClickHandlers(childrenContainer);
        } else {
            childrenContainer.innerHTML = `
                <div class="tree-node empty">
                    <span class="tree-branch">    \u2514\u2500\u2500 </span>
                    <span class="tree-node-name empty">(空資料夾)</span>
                </div>
            `;
            childrenContainer.dataset.loaded = 'true';
        }
    } catch (err) {
        console.error('Failed to load children:', err);
        childrenContainer.innerHTML = `
            <div class="tree-node error">
                <span class="tree-branch">    \u2514\u2500\u2500 </span>
                <i class="fas fa-exclamation-triangle"></i>
                <span>載入失敗</span>
            </div>
        `;
    }
}

/**
 * Show delete confirmation modal with tree view
 * @param {string} type - 'history' or 'all'
 */
async function showDeleteConfirmModal(type) {
    pendingDeleteType = type;
    pendingFolderKeys = type === 'history' ? HISTORY_FOLDERS : ALL_FOLDERS;

    // Update modal title based on type
    const modalLabel = document.getElementById('deleteTreeConfirmModalLabel');
    if (modalLabel) {
        const typeText = type === 'history' ? '歷史資料' : '所有資料';
        modalLabel.innerHTML = `<i class="fas fa-exclamation-triangle me-2 text-warning"></i>確認刪除${typeText}`;
    }

    // Close selection modal
    const selectionModal = bootstrap.Modal.getInstance(document.getElementById('clearDataModal'));
    if (selectionModal) selectionModal.hide();

    // Show confirmation modal
    const confirmModal = new bootstrap.Modal(document.getElementById('deleteTreeConfirmModal'));
    confirmModal.show();

    // Load and render folder trees
    await loadFolderTrees(pendingFolderKeys);
}

/**
 * Filter out child paths if parent directory is selected
 * This prevents "Not found" errors when deleting a folder and its contents simultaneously
 * @param {Array} items - Array of {type, path} objects
 * @returns {Array} Filtered items without redundant children
 */
function filterRedundantChildren(items) {
    // Sort by path length (shortest first = parent first)
    const sorted = [...items].sort((a, b) => a.path.length - b.path.length);
    const selectedDirs = new Set();
    const result = [];

    for (const item of sorted) {
        // Check if any parent directory is already selected
        let hasParent = false;
        for (const dir of selectedDirs) {
            if (item.path.startsWith(dir + '/')) {
                hasParent = true;
                break;
            }
        }

        if (!hasParent) {
            result.push(item);
            if (item.type === 'directory') {
                selectedDirs.add(item.path);
            }
        }
    }

    return result;
}

/**
 * Execute the pending delete operation
 */
async function executeDelete() {
    console.log('[executeDelete] Function called');
    console.log('[executeDelete] selectedItems.size:', selectedItems.size);
    console.log('[executeDelete] selectedItems:', Array.from(selectedItems));
    console.log('[executeDelete] pendingDeleteType:', pendingDeleteType);
    console.log('[executeDelete] pendingFolderKeys:', pendingFolderKeys);

    // Check if using selective deletion (items selected) or legacy mode
    const useSelectiveDelete = selectedItems.size > 0;
    console.log('[executeDelete] useSelectiveDelete:', useSelectiveDelete);

    if (!useSelectiveDelete && (!pendingDeleteType || pendingFolderKeys.length === 0)) {
        console.log('[executeDelete] Early return - no items selected and no pending delete type');
        return;
    }

    const confirmBtn = document.getElementById('confirmTreeDeleteBtn');
    if (confirmBtn) {
        confirmBtn.disabled = true;
        confirmBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 刪除中...';
    }

    let allOk = true;
    let failKeys = [];
    let deletedCount = 0;

    if (useSelectiveDelete) {
        // New selective deletion mode - use /delete-items API
        try {
            // Build items array from selectedItems
            const items = [];
            const checkboxes = document.querySelectorAll('#folderTreeView .tree-checkbox:checked');
            console.log('[executeDelete] Found checkboxes:', checkboxes.length);
            checkboxes.forEach(cb => {
                console.log('[executeDelete] Checkbox:', cb.dataset.path, cb.dataset.type);
                items.push({
                    type: cb.dataset.type || 'file',
                    path: cb.dataset.path
                });
            });
            console.log('[executeDelete] Items before filter:', items);

            // Filter out redundant children (when parent directory is selected)
            // This prevents "Not found" errors when folder is deleted before its children
            const filteredItems = filterRedundantChildren(items);
            console.log('[executeDelete] Items after filter:', filteredItems);

            if (filteredItems.length === 0) {
                console.log('[executeDelete] No items after filter, showing alert');
                alert('請選擇要刪除的項目');
                if (confirmBtn) {
                    confirmBtn.disabled = false;
                    updateDeleteButtonState();
                }
                return;
            }

            console.log('[executeDelete] Calling API /delete-items with:', filteredItems);
            const res = await fetch(apiUrl('/delete-items'), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ items: filteredItems })
            });

            const result = await res.json();
            console.log('[executeDelete] API response:', result);

            if (result.status === 'success') {
                deletedCount = result.deleted_count || 0;

                // Separate "Not found" (skipped) from real errors
                let skippedCount = 0;
                let realErrors = [];

                if (result.failed_count > 0 && result.details) {
                    result.details.forEach(d => {
                        if (d.error) {
                            // "Not found" is not a real error, just skip it
                            if (d.error === 'Not found' || d.error.includes('不存在')) {
                                skippedCount++;
                            } else {
                                realErrors.push(d.path + '（' + d.error + '）');
                            }
                        }
                    });
                }

                // Only mark as failed if there are real errors (not just "Not found")
                if (realErrors.length > 0) {
                    allOk = false;
                    failKeys = realErrors;
                } else if (skippedCount > 0 && deletedCount > 0) {
                    // Partial success - some deleted, some skipped (not found)
                    // Store skipped count for the success message
                    window._deleteSkippedCount = skippedCount;
                } else if (skippedCount > 0 && deletedCount === 0) {
                    // All items were "not found" - still OK, just nothing to delete
                    window._deleteSkippedCount = skippedCount;
                }

                // Phase 14: Store cascade delete info
                if (result.cascade_delete) {
                    window._cascadeDeleteInfo = result.cascade_delete;
                }
            } else {
                allOk = false;
                failKeys.push(result.message || '刪除失敗');
            }
        } catch (err) {
            console.error('Delete items error:', err);
            allOk = false;
            failKeys.push('API 請求失敗');
        }
    } else if (pendingDeleteType === 'history') {
        // Legacy: Use clear-history API for history folders
        try {
            const res = await fetch(apiUrl('/clear-history'), { method: 'POST' });
            const result = await res.json();
            if (result.status !== 'success') {
                allOk = false;
                failKeys.push('歷史資料（' + (result.msg || '未知錯誤') + '）');
            }
        } catch (err) {
            allOk = false;
            failKeys.push('歷史資料（API 失敗）');
        }
    } else {
        // Legacy: Clear all folders one by one
        for (let key of pendingFolderKeys) {
            try {
                const res = await fetch(apiUrl('/clear-folder'), {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ folder: key })
                });
                const data = await res.json();
                if (data.status !== 'success') {
                    allOk = false;
                    failKeys.push(key + '（' + (data.msg || '未知錯誤') + '）');
                }
            } catch (err) {
                allOk = false;
                failKeys.push(key + '（API 失敗）');
            }
        }
    }

    // Close modal
    const modal = bootstrap.Modal.getInstance(document.getElementById('deleteTreeConfirmModal'));
    if (modal) modal.hide();

    // Reset button state
    if (confirmBtn) {
        confirmBtn.disabled = false;
        confirmBtn.innerHTML = '<i class="fas fa-trash-alt"></i> 確認刪除';
    }

    // Store type before resetting for use in success handling
    const wasHistoryDelete = pendingDeleteType === 'history';
    const wasSelectiveDelete = useSelectiveDelete;

    // Reset pending state
    pendingDeleteType = null;
    pendingFolderKeys = [];
    selectedItems.clear();

    // Show result
    if (allOk) {
        if (wasSelectiveDelete) {
            // Check if there were skipped items
            const skippedCount = window._deleteSkippedCount || 0;
            delete window._deleteSkippedCount;  // Clean up

            // Phase 14: Build message with cascade delete info
            let message = '';
            const cascadeInfo = window._cascadeDeleteInfo;
            delete window._cascadeDeleteInfo;  // Clean up

            if (skippedCount > 0 && deletedCount > 0) {
                message = `已成功刪除 ${deletedCount} 個項目，${skippedCount} 個項目不存在已略過`;
            } else if (skippedCount > 0 && deletedCount === 0) {
                message = `所有選中的 ${skippedCount} 個項目均不存在，無需刪除`;
            } else {
                message = `已成功刪除 ${deletedCount} 個項目`;
            }

            // Add cascade delete info if available
            if (cascadeInfo && (cascadeInfo.sqlite_deleted > 0 || cascadeInfo.faiss_deleted > 0)) {
                message += `\n\n連動刪除：`;
                if (cascadeInfo.sqlite_deleted > 0) {
                    message += `\n• 資料庫：${cascadeInfo.sqlite_deleted} 筆記錄`;
                }
                if (cascadeInfo.faiss_deleted > 0) {
                    message += `\n• 知識庫：${cascadeInfo.faiss_deleted} 筆索引`;
                }
                message += `\n\n首頁「資料庫」計數已更新`;
            }

            alert(message);
        } else {
            alert(wasHistoryDelete ? '歷史資料已清除' : '所有資料夾已成功清空');
        }

        // Reload history or page
        if (wasHistoryDelete || wasSelectiveDelete) {
            // Reload history list
            loadHistoryPage(1);
        } else {
            location.reload();
        }
    } else {
        let alertMessage = "無法清除部分資料夾：\n";
        alertMessage += "\n失敗資料夾清單：\n";
        alertMessage += failKeys.map(k => "• " + k).join("\n");
        alertMessage += "\n\n可能原因：\n";
        alertMessage += "‧ 資料夾不存在或已清空\n";
        alertMessage += "‧ 檔案正被其他程式使用或鎖定\n";
        alertMessage += "\n請手動至雲端文件庫刪除對應檔案。\n";

        if (window.CLOUD_SYNC_URL) {
            alertMessage += "\n將自動開啟雲端文件庫：";
            alertMessage += "\n " + window.CLOUD_SYNC_URL;
        }

        alert(alertMessage);

        if (window.CLOUD_SYNC_URL) {
            window.open(window.CLOUD_SYNC_URL, "_blank");
        }
    }
}

// ============================================
// Update Clear Option Handlers to use Modal
// ============================================

// Attach handlers directly without cloneNode
document.addEventListener('DOMContentLoaded', function() {
    // Clear History Option - shows tree modal
    const clearHistoryOption = document.getElementById('clearHistoryOption');
    if (clearHistoryOption && !clearHistoryOption.dataset.treeHandlerAttached) {
        clearHistoryOption.dataset.treeHandlerAttached = 'true';
        clearHistoryOption.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            console.log('[TreeModal] clearHistoryOption clicked, showing history modal');
            showDeleteConfirmModal('history');
        });
    }

    // Clear All Option - shows tree modal
    const clearAllOption = document.getElementById('clearAllOption');
    if (clearAllOption && !clearAllOption.dataset.treeHandlerAttached) {
        clearAllOption.dataset.treeHandlerAttached = 'true';
        clearAllOption.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            console.log('[TreeModal] clearAllOption clicked, showing all modal');
            showDeleteConfirmModal('all');
        });
    }

    // Confirm Delete Button (Tree View Modal)
    // Phase 13 Fix: Use unique ID 'confirmTreeDeleteBtn' to avoid conflict with base.html
    const confirmTreeDeleteBtn = document.getElementById('confirmTreeDeleteBtn');
    console.log('[DOMContentLoaded] confirmTreeDeleteBtn element:', confirmTreeDeleteBtn);
    if (confirmTreeDeleteBtn && !confirmTreeDeleteBtn.dataset.treeHandlerAttached) {
        confirmTreeDeleteBtn.dataset.treeHandlerAttached = 'true';
        confirmTreeDeleteBtn.addEventListener('click', function(e) {
            console.log('[confirmTreeDeleteBtn] Click event fired');
            executeDelete();
        });
        console.log('[DOMContentLoaded] confirmTreeDeleteBtn handler attached');
    } else {
        console.log('[DOMContentLoaded] confirmTreeDeleteBtn handler NOT attached - element:', confirmTreeDeleteBtn, 'already attached:', confirmTreeDeleteBtn?.dataset?.treeHandlerAttached);
    }

    // ============================================
    // Phase 15: OneDrive Sync Status Handlers
    // ============================================

    // Load sync status on page load
    loadOneDriveSyncStatus();

    // Export to OneDrive button
    const exportBtn = document.getElementById('exportToOnedriveBtn');
    if (exportBtn) {
        exportBtn.addEventListener('click', handleExportToOneDrive);
    }

    // Rebuild from JSON button
    const rebuildBtn = document.getElementById('rebuildFromJsonBtn');
    if (rebuildBtn) {
        rebuildBtn.addEventListener('click', handleRebuildFromJson);
    }
});

// ============================================
// Phase 15: OneDrive Sync Status Functions
// ============================================

/**
 * Load and display OneDrive sync status
 */
async function loadOneDriveSyncStatus() {
    const syncCard = document.getElementById('syncStatusCard');
    if (!syncCard) return;

    const pendingEl = document.getElementById('syncPending');
    const syncedEl = document.getElementById('syncSynced');
    const totalEl = document.getElementById('syncTotal');
    const badgeEl = document.getElementById('syncBadge');
    const pendingCountEl = document.getElementById('syncPendingCount');
    const pathTextEl = document.getElementById('syncPathText');
    const iconEl = syncCard.querySelector('.sync-status-icon i');

    try {
        const res = await fetch('/api/v2/api/sync-status');
        const data = await res.json();

        if (data.status === 'success') {
            const pending = data.pending || 0;
            const synced = data.synced || 0;
            const total = data.total || 0;
            const onedrivePath = data.onedrive_path || '';

            // Update numbers
            if (pendingEl) pendingEl.textContent = pending;
            if (syncedEl) syncedEl.textContent = synced;
            if (totalEl) totalEl.textContent = total;
            if (pendingCountEl) pendingCountEl.textContent = pending;

            // Update badge style
            if (badgeEl) {
                badgeEl.classList.remove('synced', 'empty');
                if (total === 0) {
                    badgeEl.classList.add('empty');
                    badgeEl.innerHTML = '<span>尚無資料</span>';
                } else if (pending === 0) {
                    badgeEl.classList.add('synced');
                    badgeEl.innerHTML = '<i class="fas fa-check"></i><span>全部已同步</span>';
                } else {
                    badgeEl.innerHTML = `<span id="syncPendingCount">${pending}</span> 筆待同步`;
                }
            }

            // Update path display
            if (pathTextEl) {
                if (onedrivePath) {
                    pathTextEl.textContent = onedrivePath;
                    pathTextEl.title = onedrivePath;
                } else {
                    pathTextEl.textContent = '未設定同步路徑';
                }
            }

            // Update icon animation based on pending status
            if (iconEl && pending > 0) {
                iconEl.classList.add('fa-spin');
            } else if (iconEl) {
                iconEl.classList.remove('fa-spin');
            }
        }
    } catch (error) {
        console.error('Failed to load sync status:', error);
        if (pendingEl) pendingEl.textContent = '-';
        if (syncedEl) syncedEl.textContent = '-';
        if (totalEl) totalEl.textContent = '-';
        if (pathTextEl) pathTextEl.textContent = '載入失敗';
    }
}

/**
 * Handle export to OneDrive button click
 */
async function handleExportToOneDrive() {
    const btn = document.getElementById('exportToOnedriveBtn');
    if (!btn) return;

    // Disable button and show loading
    const originalHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i><span>匯出中...</span>';

    try {
        const res = await fetch('/api/v2/api/export-to-onedrive', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();

        if (data.status === 'success' || data.success) {
            const exported = data.exported || 0;
            const path = data.path || '';

            let message = `✅ 匯出成功！\n\n已匯出 ${exported} 筆記錄`;
            if (path) {
                message += `\n\n檔案位置：\n${path}`;
            }

            alert(message);

            // Refresh sync status
            await loadOneDriveSyncStatus();
        } else {
            const errorMsg = data.message || data.error || '匯出失敗';
            alert(`❌ 匯出失敗\n\n${errorMsg}`);
        }
    } catch (error) {
        console.error('Export to OneDrive error:', error);
        alert('❌ 匯出失敗\n\n請檢查網路連線後再試');
    } finally {
        // Restore button
        btn.disabled = false;
        btn.innerHTML = originalHtml;
    }
}

/**
 * Handle rebuild from JSON button click
 */
async function handleRebuildFromJson() {
    const btn = document.getElementById('rebuildFromJsonBtn');
    if (!btn) return;

    // Confirm before rebuilding
    if (!confirm('確定要從 json_data 重建資料庫嗎？\n\n這會：\n• 掃描所有 JSON 檔案\n• 更新 SQLite 資料庫\n• 重建 FAISS 索引\n\n此操作可能需要幾分鐘...')) {
        return;
    }

    // Disable button and show loading
    const originalHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i><span>重建中...</span>';

    try {
        const res = await fetch('/api/v2/api/rebuild-from-json', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();

        if (data.status === 'success') {
            const inserted = data.inserted || 0;
            const updated = data.updated || 0;
            const skipped = data.skipped || 0;
            const faissStatus = data.faiss_status || '';

            let message = `✅ 重建完成！\n\n`;
            message += `• 新增：${inserted} 筆\n`;
            message += `• 更新：${updated} 筆\n`;
            message += `• 略過：${skipped} 筆\n`;
            if (faissStatus) {
                message += `\n${faissStatus}`;
            }

            alert(message);

            // Refresh sync status and history list
            await loadOneDriveSyncStatus();
            loadHistoryPage(1);
        } else {
            const errorMsg = data.message || data.error || '重建失敗';
            alert(`❌ 重建失敗\n\n${errorMsg}`);
        }
    } catch (error) {
        console.error('Rebuild from JSON error:', error);
        alert('❌ 重建失敗\n\n請檢查網路連線後再試');
    } finally {
        // Restore button
        btn.disabled = false;
        btn.innerHTML = originalHtml;
    }
}
