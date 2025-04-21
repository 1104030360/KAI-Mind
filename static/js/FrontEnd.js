const summaryBox = document.getElementById('summary'); // 取得顯示統計摘要的 DOM 元素
const historyList = document.getElementById('historyList'); // 取得顯示歷史記錄的 DOM 元素
const dropArea = document.getElementById('dropArea'); // 取得拖曳上傳區域的 DOM 元素
const previewTableWrapper = document.getElementById('previewTableWrapper'); // 取得預覽表格的包裹元素
const HISTORY_MINUTES_LIMIT = 60 * 24 * 30; // ✅ 這代表 30 天（60 分鐘 * 24 小時 * 30 天）
let droppedFile = null; // 用來暫存拖曳上傳的檔案
let previewModalInstance = null; // 用來保存 Bootstrap Modal 的實例
const API_BASE = '/api/v2';
const apiUrl = (path) => `${API_BASE}${path}`;

// ✅ 建立與後端的 WebSocket 連線


function appendLogMessage(msg) {
  const logContainer = document.getElementById('logContainer');
  const entry = document.createElement('div');
  entry.className = 'log-message fade-in'; // 這裡可以改 'slide-in'
  entry.innerHTML = msg.replace(/\n/g, "<br>");
  logContainer.appendChild(entry);
  logContainer.scrollTop = logContainer.scrollHeight; // 滾到底
}


let progressPolling = null;

let lastLogCount = 0;

let cachedStorageAddress = null;

function startProgressPolling() {
  if (progressPolling) clearInterval(progressPolling);
  progressPolling = setInterval(() => {
    fetch(apiUrl('/progress'))
      .then(res => res.json())
      .then(data => {
        // 拆分 log，每行一個
        const logs = (data.progress || '').split('\n').filter(x => x);
        // 只 append 新的
        for (let i = lastLogCount; i < logs.length; i++) {
          appendLogMessage(logs[i]);
        }
        lastLogCount = logs.length;
      });
  }, 700); // 這邊你自己調，700ms 很 OK
}
function stopProgressPolling() {
  if (progressPolling) clearInterval(progressPolling);
  progressPolling = null;
  lastLogCount = 0;
}


// 分析進度 Modal 設定
const logModal = new bootstrap.Modal(document.getElementById('logModal'), {
  backdrop: 'static',
  keyboard: false
});


const logContainer = document.getElementById('logContainer');

// -- 最佳實踐：Modal 顯示/隱藏封裝 --
function showAnalysisModal() {
  logContainer.innerHTML = '<div>⏳ 開始分析...</div>';
  logModal.show();
  lastLogCount = 0;
  startProgressPolling();
}

function closeAnalysisModal() {
  logModal.hide();
  stopProgressPolling();
  lastLogCount = 0;
}


// 【可選】如果你有「查看進度」按鈕（StatusBar 上）可這樣寫：
const showLogModalBtn = document.getElementById('showLogModalBtn');
if (showLogModalBtn) {
  showLogModalBtn.onclick = () => {
    logModal.show();
    startProgressPolling();
  };
}



function updateWeightSum() {
  const severityFields = ['weightKeyword', 'weightMultiUser', 'weightEscalation'];
  const frequencyFields = ['weightConfigItem', 'weightRoleComponent', 'weightTimeCluster'];

  let severitySum = 0;
  let frequencySum = 0;

  severityFields.forEach(id => {
    const val = parseFloat(document.getElementById(id)?.value || '0');
    if (!isNaN(val)) severitySum += val;
  });

  frequencyFields.forEach(id => {
    const val = parseFloat(document.getElementById(id)?.value || '0');
    if (!isNaN(val)) frequencySum += val;
  });

  const total = severitySum + frequencySum;

  // 更新數字
  document.getElementById('severitySum').textContent = severitySum.toFixed(2);
  document.getElementById('frequencySum').textContent = frequencySum.toFixed(2);
  document.getElementById('weightSum').textContent = total.toFixed(2);

  // 更新進度條
  updateProgressBar('severityProgressFill', severitySum, 1.0);
  updateProgressBar('frequencyProgressFill', frequencySum, 1.0);
  updateProgressBar('totalProgressFill', total, 2.0);



  // 個別錯誤標紅
  const severityRow = document.getElementById('severitySumRow');
  const frequencyRow = document.getElementById('frequencySumRow');
  const totalSumRow = document.getElementById('totalSumRow'); // 👈 新增這行

  const severityTooMuch = severitySum > 1.001;
  const frequencyTooMuch = frequencySum > 1.001;
  const totalTooMuch = total > 2.001;



  // 清除原有狀態
  severityRow.classList.remove('weight-warn', 'weight-ok');
  frequencyRow.classList.remove('weight-warn', 'weight-ok');
  totalSumRow.classList.remove('weight-warn', 'weight-ok');

  // 僅當「超過」才給紅色，其餘顯示正常
  severityRow.classList.add(severityTooMuch ? 'weight-warn' : 'weight-ok');
  frequencyRow.classList.add(frequencyTooMuch ? 'weight-warn' : 'weight-ok');
  totalSumRow.classList.add(totalTooMuch ? 'weight-warn' : 'weight-ok');

  const submitBtn = document.getElementById('submitBtn');
  const allValid =
    severitySum <= 1.001 &&
    frequencySum <= 1.001 &&
    total <= 2.001;


  submitBtn.disabled = !allValid;



  // --- 加總計算完後，檢查是否超過建議值（即時提醒） ---
  if (severitySum > 1.001) {
    showToastMessage(`⚠️ 嚴重性權重加總已超過 1（目前為 ${severitySum.toFixed(2)}）`, 'error');
  }
  if (frequencySum > 1.001) {
    showToastMessage(`⚠️ 頻率權重加總已超過 1（目前為 ${frequencySum.toFixed(2)}）`, 'error');
  }
  if (total > 2.001) {
    showToastMessage(`⚠️ 總權重加總已超過 2（目前為 ${total.toFixed(2)}）`, 'error');
  }

}

/**
 * 更新進度條視覺效果
 * @param {string} elementId - 進度條元素ID
 * @param {number} currentValue - 當前值
 * @param {number} maxValue - 最大值
 */
function updateProgressBar(elementId, currentValue, maxValue) {
  const progressFill = document.getElementById(elementId);
  if (!progressFill) return;

  // 計算百分比 (限制在 0-100% 之間)
  const percentage = Math.min(100, Math.max(0, (currentValue / maxValue) * 100));

  // 更新寬度
  progressFill.style.width = `${percentage}%`;

  // 根據狀態更新顏色類別
  progressFill.classList.remove('status-error');

  // 超過最大值：錯誤狀態，添加紅色
  if (currentValue > maxValue + 0.001) {
    progressFill.classList.add('status-error');
  }
}

// 設置拖曳上傳事件的監聽器
['dragenter', 'dragover'].forEach(eventName => {
  dropArea.addEventListener(eventName, e => {
    e.preventDefault(); // 阻止預設行為（例如打開檔案）
    dropArea.classList.add('dragover'); // 增加拖曳樣式
  });
});

['dragleave', 'drop'].forEach(eventName => {
  dropArea.addEventListener(eventName, e => {
    e.preventDefault(); // 阻止預設行為
    dropArea.classList.remove('dragover'); // 移除拖曳樣式
  });
});

// 處理檔案拖曳完成的事件
dropArea.addEventListener('drop', e => {
  e.preventDefault();
  dropArea.classList.remove('dragover');
  droppedFile = e.dataTransfer.files[0];
  document.getElementById('excelFile').files = e.dataTransfer.files;
  document.getElementById('fileInfo').innerText = `已拖曳檔案：${droppedFile.name}`;
  document.getElementById('submitBtn').disabled = false;    // ✅ 自動啟用上傳按鈕

  // ✅ 拖曳新檔案時，也重設 UI
  resetUIBeforeNewUpload();
});

// ✅ 讓拖曳區域可以點擊來選擇檔案
dropArea.addEventListener('click', () => {
  document.getElementById('excelFile').click();
});




document.getElementById('resetWeightsBtn').addEventListener('click', () => {
  const defaultWeights = {
    weightKeyword: 0.5,
    weightMultiUser: 0.3,
    weightEscalation: 0.2,
    weightConfigItem: 0.5,
    weightRoleComponent: 0.3,
    weightTimeCluster: 0.2
  };

  for (const [id, val] of Object.entries(defaultWeights)) {
    const input = document.getElementById(id);
    if (input) input.value = val;
  }

  localStorage.setItem('customWeights', JSON.stringify(defaultWeights)); // ✅ 同步清掉自訂值

  showToastMessage('✅ 已重設為預設權重！', 'success'); // ✅ 綠色提示
  updateWeightSum(); // ✅ 加這行來即時刷新畫面加總與 submit 狀態

});





// Global variable to track toast timeout
let toastTimeout = null;

// ✅ 彈出提示（你已有 toast 元件）
function showToastMessage(msg, type = 'info') {
  const toast = document.getElementById('toast');

  // Clear previous timeout to prevent multiple timers
  if (toastTimeout) {
    clearTimeout(toastTimeout);
    toastTimeout = null;
  }

  let bgColor = '', textColor = '';

  switch (type) {
    case 'success':
      bgColor = 'rgba(232, 245, 233, 0.95)';
      textColor = '#2e7d32';
      break;
    case 'warning':
      bgColor = 'rgba(255, 249, 196, 0.95)';
      textColor = '#f9a825';
      break;
    case 'error':
      bgColor = 'rgba(255, 235, 238, 0.95)';
      textColor = '#c62828';
      break;
    default:
      bgColor = 'rgba(230, 240, 255, 0.95)';
      textColor = '#1565c0';
  }

  toast.innerHTML = `
  <span style="
    background: ${bgColor};
    color: ${textColor};
    padding: 10px 16px;
    border-radius: 8px;
    font-weight: 600;
    font-size: 15px;
    letter-spacing: 0.3px;
    display: block;
    text-align: center;
    max-width: 80vw;
    white-space: nowrap;
    box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  ">
    ${msg}
  </span>`;

  toast.style.display = 'block';

  // Store timeout reference for cleanup
  toastTimeout = setTimeout(() => {
    toast.style.display = 'none';
    toastTimeout = null;
  }, 3000);
}


async function getSavedSyncPath() {
  try {
    const res = await fetch(apiUrl('/storage-address'));
    const data = await res.json();
    cachedStorageAddress = data;
    return data.path || '';
  } catch {
    cachedStorageAddress = null;
    return '';
  }
}

function isValidPathFormat(path) {
  const trimmed = (path || '').trim();
  if (!trimmed) return false;
  const unixLike = trimmed.startsWith('/') || trimmed.startsWith('~/');
  const windowsDrive = /^[A-Za-z]:[\\/]/.test(trimmed);
  const networkShare = /^\\\\/.test(trimmed);
  return unixLike || windowsDrive || networkShare;
}

async function validateAndSaveSyncPath(path, options = {}) {
  const { showSuccessToast = true, quiet = false } = options;
  const statusEl = document.getElementById('syncPathStatus');
  const setStatus = (msg, variant = 'muted') => {
    if (!statusEl) return;
    statusEl.textContent = msg || '';
    statusEl.className = `d-block mt-1 ${variant === 'error' ? 'text-danger' : variant === 'success' ? 'text-success' : 'text-muted'}`;
  };

  if (!path || !path.trim()) {
    if (!quiet) showToastMessage('⚠️ 請先填入同步儲存路徑', 'warning');
    setStatus('請先填入同步路徑', 'error');
    return false;
  }

  if (!isValidPathFormat(path)) {
    if (!quiet) showToastMessage('❌ 路徑格式不正確，請填入絕對路徑，例如 /Users/you/Folder 或 C:\\\\Users\\\\you\\\\Folder', 'error');
    setStatus('路徑格式不正確，請使用絕對路徑', 'error');
    return false;
  }

  try {
    // 先檢查有效性
    const res = await fetch(apiUrl('/validate-path'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path })
    });
    const data = await res.json();
    if (!data.valid) {
      if (!quiet) showToastMessage(`❌ 路徑無效或不可寫入：${data.message || path}`, 'error');
      setStatus(data.message || '路徑無法寫入', 'error');
      return false;
    }

    // 通過驗證，再送出儲存
    const saveRes = await fetch(apiUrl('/storage-address'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path })
    });
    const saveData = await saveRes.json();
    if (saveData.status === 'success') {
      if (showSuccessToast) {
        showToastMessage(`✅ 路徑已成功儲存`, 'success');
      }
      const span = document.getElementById('currentSyncPath');
      if (span) span.innerText = saveData.path;
      setStatus(showSuccessToast ? '路徑已成功儲存' : '', showSuccessToast ? 'success' : 'muted');
      cachedStorageAddress = { path, exists: true, writable: true };
      return true;
    } else {
      if (!quiet) showToastMessage(`❌ 儲存失敗：${saveData.message || '未知錯誤'}`, 'error');
      setStatus(saveData.message || '儲存失敗', 'error');
      return false;
    }
  } catch (error) {
    if (!quiet) showToastMessage(`❌ 驗證失敗：${error.message || error}`, 'error');
    setStatus('驗證失敗，請重試', 'error');
    return false;
  }
}

async function initSyncPathUI() {
  const saved = await getSavedSyncPath();
  const input = document.getElementById('syncPathInput');
  const span = document.getElementById('currentSyncPath');
  const statusEl = document.getElementById('syncPathStatus');

  if (input && saved) input.value = saved;
  if (span && saved) span.innerText = saved;
  if (statusEl) {
    if (cachedStorageAddress?.path) {
      if (cachedStorageAddress.exists && cachedStorageAddress.writable) {
        statusEl.textContent = '已載入可寫入的同步路徑';
        statusEl.className = 'd-block mt-1 text-success';
      } else {
        statusEl.textContent = '同步路徑不可用，請重新設定';
        statusEl.className = 'd-block mt-1 text-danger';
      }
    } else {
      statusEl.textContent = '請先設定同步路徑';
      statusEl.className = 'd-block mt-1 text-muted';
    }
  }

  const testBtn = document.getElementById('testSyncPathBtn');
  if (testBtn) {
    let isProcessing = false; // Prevent multiple simultaneous clicks
    testBtn.onclick = async () => {
      if (isProcessing) return; // Ignore if already processing

      isProcessing = true;
      testBtn.disabled = true;
      const originalText = testBtn.innerText;
      testBtn.innerText = '處理中...';

      try {
        const inputValue = document.getElementById('syncPathInput').value.trim();
        await validateAndSaveSyncPath(inputValue, { showSuccessToast: true });
        await updateCloudSyncStatus();
      } finally {
        isProcessing = false;
        testBtn.disabled = false;
        testBtn.innerText = originalText;
      }
    };
  }
}

/**
 * Fetch database count (SQLite metadata) from API and update UI
 */
async function updateDatabaseCount() {
  const dbCountElement = document.getElementById('dbCount');
  const dbCountBadge = document.getElementById('db-count-status');
  const dbCountPill = document.getElementById('dbCountDisplay');

  const setCountText = (text, isConnected = false) => {
    if (dbCountElement) dbCountElement.textContent = text;
    if (dbCountBadge) {
      dbCountBadge.textContent = typeof text === 'number' ? `${text} 筆分析記錄` : text;
      dbCountBadge.className = isConnected ? 'ref-status ref-status-info' : 'ref-status ref-status-muted';
    }
    if (dbCountPill) {
      dbCountPill.classList.toggle('connected', isConnected);
      dbCountPill.classList.toggle('disconnected', !isConnected);
    }
  };

  try {
    // Prefer KB status (returns SQLite/metadata counts)
    const res = await fetch(apiUrl('/kb-status'));
    if (!res.ok) throw new Error(`kb-status ${res.status}`);
    const data = await res.json();
    const count = Number.isFinite(data.total_records) ? data.total_records : 0;
    setCountText(count, count > 0);
  } catch (error) {
    console.error('Failed to fetch database count, fallback to history-list:', error);
    try {
      const res = await fetch(apiUrl('/history-list'));
      const data = await res.json();
      const count =
        (typeof data.total === 'number' && data.total) ||
        (typeof data.count === 'number' && data.count) ||
        (Array.isArray(data.results) ? data.results.length : 0) ||
        0;
      setCountText(count, count > 0);
    } catch (fallbackErr) {
      console.error('Fallback history-list failed:', fallbackErr);
      setCountText('無法取得', false);
    }
  }
}

/**
 * Check cloud sync connection status and update UI
 * Reads from API first, then falls back to StorageAddress/SyncAddress.json
 */
async function updateCloudSyncStatus() {
  let spStatusDisplay;
  let spStatusText;
  let spStatusDot;
  let sharepointBadge;
  try {
    spStatusDisplay = document.getElementById('spStatusDisplay');
    spStatusText = document.getElementById('spStatusText');
    spStatusDot = document.getElementById('spStatusDot');
    sharepointBadge = document.getElementById('sharepoint-status');

    if (!spStatusDisplay && !sharepointBadge) return;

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

    // 與舊的 cloudSyncBadge 相容
    if (sharepointBadge) {
      sharepointBadge.textContent = connected ? '雲端 已連接' : '雲端 未連接';
      sharepointBadge.className = connected ? 'ref-status ref-status-success' : 'ref-status ref-status-muted';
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
    if (sharepointBadge) {
      sharepointBadge.textContent = '雲端 未連接';
      sharepointBadge.className = 'ref-status ref-status-muted';
    }
  }
}





// 全域變數：是否跳過同步路徑驗證
let skipSyncValidation = false;

const SYNC_MODAL_DEFAULT_TITLE = '同步路徑未設定';
const SYNC_MODAL_DEFAULT_BODY = '您尚未設定雲端同步路徑（OneDrive/SharePoint）。<br>檔案將只儲存在本機，不會自動同步到雲端。';

function restoreSyncModalText() {
  const titleEl = document.getElementById('syncPathModalTitle');
  const bodyEl = document.getElementById('syncPathModalBody');
  if (titleEl) titleEl.innerText = SYNC_MODAL_DEFAULT_TITLE;
  if (bodyEl) bodyEl.innerHTML = SYNC_MODAL_DEFAULT_BODY;
}

function showSyncConfirmationModal(options) {
  const { title, body, onConfirm } = options || {};
  const modalEl = document.getElementById('syncPathConfirmModal');
  const confirmBtn = document.getElementById('confirmUploadWithoutSyncBtn');
  const titleEl = document.getElementById('syncPathModalTitle');
  const bodyEl = document.getElementById('syncPathModalBody');

  if (!modalEl || !confirmBtn || !window.bootstrap?.Modal) return false;

  if (titleEl && title) titleEl.innerText = title;
  if (bodyEl && body) bodyEl.innerHTML = body;

  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  const restoreOnce = () => {
    restoreSyncModalText();
    modalEl.removeEventListener('hidden.bs.modal', restoreOnce);
  };
  modalEl.addEventListener('hidden.bs.modal', restoreOnce);

  confirmBtn.onclick = async () => {
    modal.hide();
    restoreSyncModalText();
    if (typeof onConfirm === 'function') {
      await onConfirm();
    }
  };

  modal.show();
  return true;
}

// 表單提交事件
document.getElementById('uploadForm').addEventListener('submit', async function (e) {
  e.preventDefault(); // 阻止表單的預設提交行為（避免整頁刷新）
  const submitBtn = document.getElementById('submitBtn'); // 確保作用域內有定義

  // ✅ 檢查同步路徑是否有效（可選）
  const syncPathInput = document.getElementById('syncPathInput');
  const syncPath = syncPathInput ? syncPathInput.value.trim() : '';

  // 將後續流程封裝成函式，避免因 requestSubmit 失效造成卡住
  const proceedUpload = async () => {
    // 重置跳過標誌（下次上傳時重新檢查）
    const currentSkipFlag = skipSyncValidation;
    skipSyncValidation = false;

    // 如果有填寫同步路徑，則驗證
    if (syncPath && !currentSkipFlag) {
      const alreadyValid =
        cachedStorageAddress &&
        cachedStorageAddress.path &&
        cachedStorageAddress.path === syncPath &&
        cachedStorageAddress.exists &&
        cachedStorageAddress.writable;

      if (!alreadyValid) {
        const valid = await validateAndSaveSyncPath(syncPath, { showSuccessToast: false, quiet: true });
        if (!valid) {
          const shown = showSyncConfirmationModal({
            title: '同步路徑不可用',
            body: '偵測到同步路徑不可用。這次上傳僅儲存在本機，不會同步到雲端。',
            onConfirm: async () => {
              skipSyncValidation = true;
              await proceedUpload();
            }
          });
          if (shown) return;
          // 如果無法顯示 Modal，也允許以本機模式繼續
          skipSyncValidation = true;
          return await proceedUpload();
        }
        cachedStorageAddress = { path: syncPath, exists: true, writable: true };
      }
    }


    const fileInput = document.getElementById('excelFile'); // 取得檔案輸入框
    const file = droppedFile || fileInput.files[0]; // 優先使用拖曳的檔案，否則使用輸入框選擇的檔案
    const spinner = document.getElementById('spinner'); // 取得加載指示器
    const resultDiv = document.getElementById('result'); // 取得結果顯示區域
    const toast = document.getElementById('toast'); // 取得提示訊息區域
    const summaryBox = document.getElementById('summary'); // 取得統計摘要區域
    const historyList = document.getElementById('historyList'); // 取得歷史記錄區域
    const fileInfo = document.getElementById('fileInfo'); // 取得檔案資訊顯示區域
    const progressFill = document.getElementById('progressFill'); // 取得進度條填充區域
    const progressContainer = document.getElementById('uploadProgress'); // 取得進度條容器
    const progressPercent = document.getElementById('progressPercent'); // 取得進度百分比顯示區域
    // 原始權重（0.0~1.0）
    const rawWeights = {
      keyword: parseFloat(document.getElementById('weightKeyword')?.value || 0.5),
      multi_user: parseFloat(document.getElementById('weightMultiUser')?.value || 0.3),
      escalation: parseFloat(document.getElementById('weightEscalation')?.value || 0.2),
      component_freq: parseFloat(document.getElementById('weightConfigItem')?.value || 0.5),
      entity_freq: parseFloat(document.getElementById('weightRoleComponent')?.value || 0.3),
      time_cluster: parseFloat(document.getElementById('weightTimeCluster')?.value || 0.2)
    };
    // ✅ 先檢查加總（以 1 為基準）
    const severityTotal = rawWeights.keyword + rawWeights.multi_user + rawWeights.escalation;
    const frequencyTotal = rawWeights.component_freq + rawWeights.entity_freq + rawWeights.time_cluster;
    const overallTotal = severityTotal + frequencyTotal;

    if (severityTotal > 1.001 || frequencyTotal > 1.001 || overallTotal > 2.001) {
      alert(
        `❌ 權重加總超出限制：\n` +
        `🧠 嚴重性：${severityTotal.toFixed(2)} / 1.00\n` +
        `📊 頻率：${frequencyTotal.toFixed(2)} / 1.00\n` +
        `🔢 總加總：${overallTotal.toFixed(2)} / 2.00\n\n` +
        `請調整後再重新上傳！`
      );
      return;
    }
    // ✅ 再轉為 0~10 區間給後端
    const weights = {
      keyword: rawWeights.keyword * 10,
      multi_user: rawWeights.multi_user * 10,
      escalation: rawWeights.escalation * 10,
      component_freq: rawWeights.component_freq * 10,
      entity_freq: rawWeights.entity_freq * 10,
      time_cluster: rawWeights.time_cluster * 10
    };
    if (!file) {
      alert('請選擇檔案'); // 如果沒有檔案，顯示提示訊息
      spinner.style.display = 'none'; // 隱藏加載指示器
      progressContainer.style.display = 'none'; // 隱藏進度條容器
      return;
    }
    if (submitBtn && submitBtn.disabled) {
      alert('⚠️ 權重設定不正確，請確認嚴重性與頻率加總是否為 10');
      return;
    }


    const resolutionPriority = [];
    for (let i = 1; i <= 8; i++) {
      const val = document.getElementById(`resolutionField${i}`)?.value;
      if (val) resolutionPriority.push(val);
    }

    const summaryPriority = [];
    for (let i = 1; i <= 8; i++) {
      const val = document.getElementById(`summaryField${i}`)?.value;
      if (val) summaryPriority.push(val);
    }

    // 先檢查 Summary，確保缺少兩者時優先提示 Summary
    if (summaryPriority.length === 0) {
      showToastMessage('⚠️ 請至少選擇一個 Summary 欄位作為分析依據', 'warning');
      return;
    }

    // Summary 檢查完再檢查 Resolution
    if (resolutionPriority.length === 0) {
      showToastMessage('⚠️ 請至少選擇一個 Resolution 欄位作為分析依據', 'warning');
      return;
    }




    // =========================================================================
    // 【需求 2】新一輪分析前，清空上一輪所有預覽結果
    // =========================================================================
    resetUIBeforeNewUpload();

    const formData = new FormData(); // 建立表單資料物件
    formData.append('file', file); // 將檔案加入表單資料
    formData.append('weights', JSON.stringify(weights)); // 將權重物件轉為 JSON 字串並加入表單資料
    formData.append('resolution_priority', JSON.stringify(resolutionPriority));
    formData.append('summary_priority', JSON.stringify(summaryPriority));


    const xhr = new XMLHttpRequest(); // 建立 XMLHttpRequest 物件
    xhr.open('POST', apiUrl('/upload'), true); // 設定請求方法和目標 URL
    xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest'); // 設定請求標頭，表明這是 AJAX 請求
    // 上傳進度監控
    xhr.upload.onprogress = function (event) {
      if (event.lengthComputable) {
        const percent = (event.loaded / event.total) * 100; // 計算上傳進度百分比
        progressFill.style.width = percent.toFixed(2) + '%'; // 更新進度條寬度
        progressPercent.innerText = percent.toFixed(0) + '%'; // 更新進度百分比文字
      }
    };





  // 在送出前檢查是否重複上傳
  const checkDuplicateAndUpload = async () => {
    const filename = file.name;

    // 第一步：快速比對檔名
    const xhrCheck = new XMLHttpRequest();
    xhrCheck.open('GET', apiUrl('/files'), true);
    xhrCheck.onload = async function () {
      if (xhrCheck.status === 200) {
        const existingFiles = JSON.parse(xhrCheck.responseText).files;
        if (existingFiles.includes(filename)) {
          spinner.style.display = 'none';
          progressContainer.style.display = 'none';
          alert(`❌ 檔案 "${filename}" 已存在，請重新命名`);
          fileInfo.innerText = `❌ "${filename}" 已存在`;
          fileInfo.style.color = 'red';
          return;
        }

        // 第二步：比對檔案內容
        const checkFormData = new FormData();
        checkFormData.append("file", file);
        const res = await fetch(apiUrl('/compare-file'), {
          method: "POST",
          body: checkFormData
        });

        const result = await res.json();



        if (result.duplicate) {
          console.log("⚠️ 偵測內容重複，彈出確認");
          spinner.style.display = 'none';
          progressContainer.style.display = 'none';
          const modal = new bootstrap.Modal(document.getElementById('duplicateConfirmModal'));
          modal.show();
          document.getElementById('confirmUploadBtn').onclick = () => {
            modal.hide();



            // ⬇️ 補上這三行，讓 UI 重新顯示 loading 狀態
            spinner.style.display = 'block';
            progressFill.style.width = '0%';
            progressPercent.innerText = '0%';
            progressContainer.style.display = 'block';

            // 👇 這裡加四行
            window.kbBuilding = true;
            window.kbToastShown = false;
            kbAnalysisTriggered = true;
            showKbStatusBar();
            pollKbStatus();


            showAnalysisModal(); // <-- 這裡也要呼叫





            window.kbLocked = true;   // ✅ 一送出就鎖定
            xhr.send(formData);  // ✅ 真正分析上傳
          };
        } else {


          // 👇 這裡也一樣加
          window.kbBuilding = true;
          window.kbToastShown = false;
          kbAnalysisTriggered = true;
          showKbStatusBar();
          pollKbStatus();
          window.kbLocked = true; // 🔒 新增這行
          showAnalysisModal(); // <-- 加這行



          console.log("✅ 無重複內容，直接上傳");
          xhr.send(formData);  // 無重複就直接送
        }
      } else {
        alert("⚠️ 無法檢查檔名是否重複");
      }


    };
    xhrCheck.onerror = () => alert("⚠️ 檢查檔名時發生錯誤");
    xhrCheck.send();
  };

  // 處理上傳完成的回應
    xhr.onload = function () {
      spinner.style.display = 'none'; // 隱藏加載指示器
      progressContainer.style.display = 'none'; // 隱藏進度條容器
      if (xhr.status === 200) {
        const data = JSON.parse(xhr.responseText); // 解析伺服器回應的 JSON 資料
        console.log("✅ 後端回傳內容：", data);
        localStorage.setItem('lastResult', JSON.stringify({
          uid: data.uid,
          file: file.name,
          summary: summaryBox.innerHTML,
          analysisTime: data.data[0]?.analysisTime || new Date().toISOString(),
          data: data.data
        })); // 儲存最後的結果到 localStorage


      kbAnalysisTriggered = true;  // ✅ 表示這次真的送出分析了
      showKbStatusBar();          // ✅ 主動顯示提示條（不用等輪詢）
      pollKbStatus();             // ✅ 啟動輪詢，等建庫結束再自動隱藏

        if (data.error) {
          resultDiv.innerHTML = `<p style="color:red">錯誤：${data.error}</p>`; // 顯示錯誤訊息
          resultDiv.style.display = 'block'; // 顯示結果區域
          console.error('伺服器回傳錯誤：', data.error); // 在控制台輸出錯誤訊息



          closeAnalysisModal(); // ← 取代

          return;
        }

      const resultText = JSON.stringify(data.data, null, 2); // 將結果資料轉為格式化的 JSON 字串

      // Risk level 映射函數：中文 → CSS 類名
      const getRiskLevelClass = (riskLevel) => {
        const riskMap = {
          '高風險': 'risk-high',
          '中風險': 'risk-medium',
          '低風險': 'risk-low',
          '忽略': 'risk-low'
        };
        return riskMap[riskLevel] || 'risk-low';
      };

      // ✅ 渲染表格 HTML (iOS Style with Bi-directional Scroll)
      // 重要對應說明：Incident ID 欄位對應 Excel 第一欄 "Incident number"
      const tableHtml = `
            <div class="ios-scroll-container">
                <table id="resultTable" class="ios-table">
                <thead>
                    <tr>
                    <th style="min-width:100px;">Incident ID</th>
                    <th style="min-width:150px;">Config Item</th>
                    <th style="min-width:80px;">Severity<br><small>(0–1)</small></th>
                    <th style="min-width:80px;">Frequency<br><small>(0–1)</small></th>
                    <th style="min-width:80px;">Impact<br><small>(0–1)</small></th>
                    <th style="min-width:100px;">Risk Level</th>
                    <th style="min-width:200px;">Problem</th>
                    <th style="min-width:200px;">Solution</th>
                    <th style="min-width:100px;">Location</th>
                    </tr>
                </thead>
                <tbody>
                    ${data.data.map(item => {
        const riskClass = getRiskLevelClass(item.riskLevel);
        return `
                        <tr>
                        <td class="fw-medium text-primary">${item.id || ''}</td>
                        <td class="fw-semibold">${item.component || ''}</td>
                        <td>${(item.severityScore / 10).toFixed(2)}</td>
                        <td>${(item.frequencyScore / 20).toFixed(2)}</td>
                        <td>${(item.impactScore / 30).toFixed(2)}</td>
                        <td class="risk-level-cell"><span class="ios-badge ${riskClass}">${item.riskLevel}</span></td>
                        <td class="text-secondary">${item.problem || '—'}</td>
                        <td class="text-secondary">${item.solution || '—'}</td>
                        <td class="text-muted">${item.location || '—'}</td>
                        </tr>
                        `;
      }).join('')}
                </tbody>
                </table>
            </div>
            `;
      resultDiv.innerHTML = tableHtml; // 更新結果區域的 HTML
      resultDiv.style.display = 'block'; // 顯示結果區域

      // 初始化 DataTable 並插入按鈕
      $(document).ready(function () {
        const table = $('#resultTable').DataTable({
          pageLength: 10, // 每頁顯示 10 筆資料
          language: {
            search: "搜尋：", // 搜尋框的提示文字 (removed emoji)
            lengthMenu: "顯示 _MENU_ 筆資料", // 每頁顯示筆數的選單文字
            info: "第 _START_ 到 _END_ 筆，共 _TOTAL_ 筆", // 資訊文字
            paginate: {
              previous: "上一頁", // 分頁的上一頁文字
              next: "下一頁" // 分頁的下一頁文字
            }
          },
          initComplete: function () {
            // 創建一個控制欄容器
            const controlsWrapper = document.createElement('div');
            controlsWrapper.className = 'datatable-controls-wrapper';
            controlsWrapper.style.cssText = 'display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; flex-wrap: wrap; gap: 0.5rem;';

            // 左側：長度控制
            const lengthControl = document.querySelector('.dataTables_length');

            // 右側：搜尋控制
            const searchControl = document.querySelector('.dataTables_filter');

            // 創建按鈕容器（放在中間或右側）
            const buttonContainer = document.createElement('div');
            buttonContainer.style.cssText = 'display: flex; align-items: center; gap: 0.75rem;';

            // 建立預覽按鈕
            const previewBtn = document.createElement('button');
            previewBtn.className = 'btn btn-sm btn-outline-primary';
            previewBtn.id = 'previewAllBtn';
            previewBtn.innerHTML = '\u003ci class="fas fa-eye me-1"\u003e\u003c/i\u003e預覽資料';

            // 建立提醒文字
            const infoSpan = document.createElement('small');
            infoSpan.className = "text-muted";
            infoSpan.style.cssText = "font-size: 0.85rem; white-space: nowrap;";
            infoSpan.innerHTML = '\u003ci class="fas fa-info-circle me-1"\u003e\u003c/i\u003e僅顯示前 100 筆，完整下載請至歷史紀錄';

            buttonContainer.appendChild(previewBtn);
            buttonContainer.appendChild(infoSpan);

            // 將控制項插入到 DataTable 包裝器的上方
            const tableWrapper = document.querySelector('#resultTable').parentElement;
            tableWrapper.parentElement.insertBefore(controlsWrapper, tableWrapper);

            // 重新組織控制項
            controlsWrapper.appendChild(lengthControl);
            controlsWrapper.appendChild(buttonContainer);
            controlsWrapper.appendChild(searchControl);

            // 綁定按鈕的點擊事件
            previewBtn.onclick = function () {
              const modalContent = document.getElementById('modalContent'); // 取得 Modal 的內容區域
              const headers = ["Incident ID", "Config Item", "Severity (0–1)", "Frequency (0–1)", "Impact (0–1)", "Risk Level", "Problem", "Solution", "Location"];

              // 使用 modal-table-wrapper 包裹表格以支援滾動
              let html = `\u003cdiv class="modal-table-wrapper"\u003e\u003ctable class="ios-table"\u003e\u003cthead\u003e\u003ctr\u003e`;
              headers.forEach(h => html += `\u003cth\u003e${h}\u003c/th\u003e`); // 生成表格標題列
              html += `\u003c/tr\u003e\u003c/thead\u003e\u003ctbody\u003e`;

              // Risk level 映射函數：中文 → CSS 類名
              const getRiskLevelClass = (riskLevel) => {
                const riskMap = {
                  '高風險': 'risk-high',
                  '中風險': 'risk-medium',
                  '低風險': 'risk-low',
                  '忽略': 'risk-low'
                };
                return riskMap[riskLevel] || 'risk-low';
              };

              data.data.forEach(item => {
                const riskClass = getRiskLevelClass(item.riskLevel);
                html += `
                                    \u003ctr\u003e
                                    \u003ctd class="fw-medium text-primary"\u003e${item.id || ''}\u003c/td\u003e
                                    \u003ctd class="fw-semibold"\u003e${item.component || ''}\u003c/td\u003e
                                    \u003ctd\u003e${(item.severityScore / 10).toFixed(2)}\u003c/td\u003e
                                    \u003ctd\u003e${(item.frequencyScore / 20).toFixed(2)}\u003c/td\u003e
                                    \u003ctd\u003e${(item.impactScore / 30).toFixed(2)}\u003c/td\u003e
                                    \u003ctd class="risk-level-cell"\u003e\u003cspan class="ios-badge ${riskClass}"\u003e${item.riskLevel}\u003c/span\u003e\u003c/td\u003e
                                    \u003ctd class="text-secondary"\u003e${item.problem || '—'}\u003c/td\u003e
                                    \u003ctd class="text-secondary"\u003e${item.solution || '—'}\u003c/td\u003e
                                    \u003ctd class="text-muted"\u003e${item.location || '—'}\u003c/td\u003e
                                    \u003c/tr\u003e
                                `;
              });
              html += `\u003c/tbody\u003e\u003c/table\u003e\u003c/div\u003e`;
              modalContent.innerHTML = html; // 更新 Modal 的內容

              // 顯示 Modal
              const modal = new bootstrap.Modal(document.getElementById('previewModal'));
              modal.show();
            };
          }
        });
      });
      updateSummary(data.jsonFilename); // 更新統計摘要
      // 顯示分析完成提示
      const analysisTime = data.data[0]?.analysisTime || '未知時間';

        if (typeof loadHistoryFromAPI === "function") loadHistoryFromAPI();

        // ✅ 清除檔案資訊
        document.getElementById('excelFile').value = "";
        droppedFile = null;
        document.getElementById('fileInfo').innerText = ""; // 清空檔案資訊顯示


        // 分析結束
        closeAnalysisModal(); // ← 取代




      }
      else {
        // 嘗試解析後端的錯誤訊息
        let errorMessage = '伺服器錯誤，請稍後再試。';
        try {
          const errorData = JSON.parse(xhr.responseText);
          if (errorData.message) {
            // 保留換行符號，使用 <pre> 標籤顯示格式化訊息
            errorMessage = errorData.message;
          }
        } catch (e) {
          console.error('無法解析錯誤回應');
        }

        resultDiv.innerHTML = `<div style="color:red; white-space: pre-wrap; font-family: monospace; background: #fff5f5; padding: 16px; border-radius: 8px; border-left: 4px solid #e53e3e;">${errorMessage}</div>`;
        resultDiv.style.display = 'block';
        console.error('HTTP 狀態碼：', xhr.status);
        console.log('📦 Response Text:', xhr.responseText);
        closeAnalysisModal(); // ← 關閉進度 modal
      }
    };
    xhr.onerror = function () {
      spinner.style.display = 'none'; // 隱藏加載指示器
      progressContainer.style.display = 'none'; // 隱藏進度條容器
      resultDiv.innerHTML = '<p style="color:red">發生錯誤，請稍後再試。</p>'; // 顯示錯誤訊息
      resultDiv.style.display = 'block'; // 顯示結果區域
      console.error("XHR Error 狀態碼：", xhr.status, "回應：", xhr.responseText);
      closeAnalysisModal(); // ← 取代

    };
    document.getElementById('previewTableArea').style.display = 'none'; // 隱藏預覽表格區域
    document.getElementById('fieldSelectorBlock').style.display = 'none'; // 隱藏欄位選擇區域
    checkDuplicateAndUpload();  // 啟動檢查並上傳流程
  }; // end proceedUpload

  // 如果同步路徑為空且尚未確認跳過
  if (!syncPath && !skipSyncValidation) {
    const shown = showSyncConfirmationModal({
      title: SYNC_MODAL_DEFAULT_TITLE,
      body: SYNC_MODAL_DEFAULT_BODY,
      onConfirm: async () => {
        skipSyncValidation = true;
        await proceedUpload();
      }
    });
    if (shown) return;
    console.warn('[upload] syncPathConfirmModal not ready, proceed with local-only upload');
    skipSyncValidation = true;
    await proceedUpload();
    return;
  }

  await proceedUpload();
});


async function loadHistoryFromAPI() {
  const res = await fetch(apiUrl('/history-list'));
  const data = await res.json();
  const records = data.results || data.records || [];
  historyList.innerHTML = "";
  records.forEach(record => {
    // ✅ 修正欄位名稱對應：後端返回 file_name 和 created_at
    // 同時保留舊欄位名稱相容性（file, time）
    renderHistoryItem(
      record.uid,
      record.file_name || record.file || 'unknown',
      record.summary || '',
      record.created_at || record.time || ''
    );
  });
}


// 把舊的 addHistoryItem 改成 renderHistoryItem，並且**只做畫面渲染，不寫 localStorage**
function renderHistoryItem(uid, fileName, summaryText, analysisTime) {
  // ✅ 安全處理時間格式，避免 "Invalid Date"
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

  // ✅ 確保 fileName 有值
  const safeFileName = fileName || 'unknown';

  const li = document.createElement('li');
  li.innerHTML = `
        <strong>${safeFileName}</strong> - ${displayTime}<br>
        <span>${summaryText}</span><br>
        <a href="${apiUrl('/get-json')}?uid=${uid}" download="${uid}.json" class="text-decoration-none"><i class="fas fa-file-code me-1"></i>下載 JSON</a> |
        <a href="${apiUrl('/download-excel')}?uid=${uid}" download class="text-decoration-none"><i class="fas fa-file-excel me-1"></i>分析 Excel</a> |
        <a href="${apiUrl('/download-original')}?uid=${uid}" download class="text-decoration-none"><i class="fas fa-file-import me-1"></i>原始 Excel</a>
    `;
  historyList.prepend(li);
}


//---------------------------------------------------------------------------------------
function previewExcel(file) {
  const formData = new FormData();
  formData.append('file', file);

  fetch(apiUrl('/preview'), {
    method: 'POST',
    body: formData
  })
    .then(res => res.json())
    .then(data => {
      if (data.error) {
        alert(`❌ 預覽失敗：${data.error}`);
        return;
      }

      renderPreviewTable(data.columns, data.rows);
      populateFieldSelectors(data.columns);
    })
    .catch(err => {
      console.error('❌ 預覽錯誤：', err);
      alert('無法預覽檔案，請稍後再試');
    });
}

/**
 * 渲染 Excel 預覽表格
 *
 * ✅ 重要對應說明：
 * - Excel 第一欄 "Incident number" 會在後端處理時對應到 "id" 欄位
 * - 分析結果中的 item.id 即為原始 Excel 的 Incident number
 * - 此對應關係在 services/ticket_service.py:599-611 中處理
 * - 支援多種欄位名稱變體：Incident number, Incident Number, ID, id 等
 */
function renderPreviewTable(columns, rows) {
  if (!columns || !rows) return;
  let html = '<table class="table table-bordered table-sm"><thead><tr>';

  columns.forEach(col => {
    // ✅ 標註：第一欄 "Incident Number" 將作為分析結果的 ID
    html += `<th>${col}</th>`;
  });
  html += '</tr></thead><tbody>';

  rows.forEach(row => {
    html += '<tr>';
    columns.forEach(col => {
      html += `<td>${row[col] || ''}</td>`;
    });
    html += '</tr>';
  });

  html += '</tbody></table>';
  previewTableWrapper.innerHTML = html;
  document.getElementById('previewTableArea').style.display = 'block';
}




/**
 * 更新欄位選項狀態 - 處理已選取選項的禁用
 * 以及順序選取邏輯（必須先選完第 N 順位，才能選第 N+1 順位）
 */
function updateFieldOptionStates() {
  // ✅ 自動產生 Resolution 欄位 ID 陣列
  const resolutionIds = Array.from({ length: 8 }, (_, i) => `resolutionField${i + 1}`);
  const summaryIds = Array.from({ length: 8 }, (_, i) => `summaryField${i + 1}`);

  const updateGroup = (ids) => {
    const values = ids.map(id => document.getElementById(id).value);

    // ✅ 找出第一個尚未選取的順位索引
    let firstEmptyIndex = ids.findIndex(id => !document.getElementById(id).value);
    if (firstEmptyIndex === -1) firstEmptyIndex = ids.length; // 全部都已選取

    ids.forEach((id, index) => {
      const select = document.getElementById(id);
      const currentValue = select.value;
      const selectedSet = new Set(values);

      // ✅ 順序鎖定邏輯：只有前一個順位已選取，才能解鎖當前順位
      // 第一順位永遠可選；第 N+1 順位需要第 N 順位有值
      const isUnlocked = index <= firstEmptyIndex;

      // 如果當前順位被鎖定（前面有空的順位），則禁用整個 select
      select.disabled = !isUnlocked;

      // ✅ 如果前面的順位被清空，自動清空後面所有順位
      if (!isUnlocked && currentValue) {
        select.value = '';
      }

      Array.from(select.options).forEach(opt => {
        if (!opt.value) return; // 跳過空白選項

        const usedElsewhere = selectedSet.has(opt.value) && opt.value !== currentValue;
        opt.disabled = usedElsewhere;

        // 🔁 動態更新顯示文字（避免重複標籤）
        const baseLabel = opt.value.replace(/\(已選取\)$/g, '').trim();
        opt.textContent = usedElsewhere ? `${baseLabel}（已選取）` : baseLabel;
      });
    });
  };

  updateGroup(resolutionIds);
  updateGroup(summaryIds);
}



function populateFieldSelectors(columns) {
  // ✅ 自動生成 resolutionField1～8 和 summaryField1～8
  const resolutionIds = Array.from({ length: 8 }, (_, i) => `resolutionField${i + 1}`);
  const summaryIds = Array.from({ length: 8 }, (_, i) => `summaryField${i + 1}`);
  const fieldIds = [...resolutionIds, ...summaryIds];

  fieldIds.forEach((id, index) => {
    const sel = document.getElementById(id);
    if (!sel) return;
    sel.innerHTML = '<option value="">（請選擇欄位）</option>' +
      columns.map(c => `<option value="${c}">${c}</option>`).join('');
    sel.onchange = updateFieldOptionStates; // ✅ 確保 onchange 邏輯仍有效

    // ✅ 初始化時：只有第一順位（resolutionField1, summaryField1）可選
    // 每組 8 個欄位，第一個（index 0 或 8）啟用，其餘禁用
    const isFirstInGroup = (index % 8 === 0);
    sel.disabled = !isFirstInGroup;
  });

  // ✅ 顯示欄位選擇區塊
  document.getElementById('fieldSelectorBlock').style.display = 'block';
}


// 更新統計摘要的函數，根據後端傳回的資料進行統計
async function updateSummary(data) {
  // 若傳進來是字串（json 檔名），就自動 fetch 資料再呼叫自己
  if (typeof data === "string") {
    try {
      // 從檔名中提取 UID（移除 .json 副檔名）
      const uid = data.replace(/\.json$/, '');
      const res = await fetch(`${apiUrl('/get-json')}?uid=${uid}`);
      if (!res.ok) {
        summaryBox.innerHTML = `❌ 讀取分析失敗：${data}`;
        return;
      }
      const json = await res.json();
      // 再呼叫自己，塞進真正的 data 陣列
      return updateSummary(json.data || []);
    } catch (err) {
      summaryBox.innerHTML = `❌ 讀取分析失敗：${data}`;
      return;
    }
  }

  // =========================================================================
  // 【需求 2】本次分析摘要 - 專業設計風格（移除 Emoji）
  // 參考 Dashboard Analytics Summary UI 最佳實踐：
  // - 清晰的標題說明這是「本次」分析結果
  // - 使用 Stats Cards 呈現關鍵數字
  // - 色彩編碼快速識別風險等級
  // =========================================================================
  const total = data.length;
  const high = data.filter(d => d.riskLevel === '高風險').length;
  const medium = data.filter(d => d.riskLevel === '中風險').length;
  const low = data.filter(d => d.riskLevel === '低風險').length;
  const ignore = data.filter(d => d.riskLevel === '忽略').length;

  // 計算百分比
  const pctHigh = total > 0 ? ((high / total) * 100).toFixed(1) : 0;
  const pctMedium = total > 0 ? ((medium / total) * 100).toFixed(1) : 0;
  const pctLow = total > 0 ? ((low / total) * 100).toFixed(1) : 0;
  const pctIgnore = total > 0 ? ((ignore / total) * 100).toFixed(1) : 0;

  // 專業風格的統計摘要 HTML (Modern SaaS Style)
  summaryBox.innerHTML = `
        <div class="analysis-dashboard">
            <div class="dashboard-header">
                <div>
                    <h4 class="dashboard-title">分析結果摘要</h4>
                    <p class="dashboard-subtitle">檔案風險檢測統計概覽</p>
                </div>
                <div class="total-badge">
                    <span class="total-label">Total</span>
                    <span class="total-number">${total}</span>
                </div>
            </div>

            <div class="risk-distribution">
                <div class="distribution-bar">
                    <div class="bar-segment high" style="width: ${pctHigh}%" title="高風險: ${pctHigh}%"></div>
                    <div class="bar-segment medium" style="width: ${pctMedium}%" title="中風險: ${pctMedium}%"></div>
                    <div class="bar-segment low" style="width: ${pctLow}%" title="低風險: ${pctLow}%"></div>
                    <div class="bar-segment ignore" style="width: ${pctIgnore}%" title="忽略: ${pctIgnore}%"></div>
                </div>
            </div>

            <div class="metrics-grid">
                <div class="metric-item is-high">
                    <div class="metric-header">
                        <span class="dot"></span>
                        <span class="label">高風險</span>
                    </div>
                    <div class="metric-body">
                        <span class="value">${high}</span>
                        <span class="percentage">${pctHigh}%</span>
                    </div>
                </div>

                <div class="metric-item is-medium">
                    <div class="metric-header">
                        <span class="dot"></span>
                        <span class="label">中風險</span>
                    </div>
                    <div class="metric-body">
                        <span class="value">${medium}</span>
                        <span class="percentage">${pctMedium}%</span>
                    </div>
                </div>

                <div class="metric-item is-low">
                    <div class="metric-header">
                        <span class="dot"></span>
                        <span class="label">低風險</span>
                    </div>
                    <div class="metric-body">
                        <span class="value">${low}</span>
                        <span class="percentage">${pctLow}%</span>
                    </div>
                </div>

                <div class="metric-item is-ignore">
                    <div class="metric-header">
                        <span class="dot"></span>
                        <span class="label">忽略</span>
                    </div>
                    <div class="metric-body">
                        <span class="value">${ignore}</span>
                        <span class="percentage">${pctIgnore}%</span>
                    </div>
                </div>
            </div>
        </div>
    `;
  summaryBox.style.display = 'block';
  // =========================================================================
}


// ==================== 主應用初始化 ====================
// Phase: System Check Loading Screen (2025-11-27)
// 將原有初始化邏輯移到此函數，由 SystemChecker 完成後調用

async function initializeMainApp() {
  // ✅ 確保 spinner 在頁面載入時隱藏
  const spinner = document.getElementById('spinner');
  if (spinner) spinner.style.display = 'none';

  await initSyncPathUI();

  // ✅ 載入雲端同步連線狀態
  await updateCloudSyncStatus();

  // ✅ 載入資料庫筆數
  await updateDatabaseCount();

  loadHistoryFromAPI(); // ✅ 頁面載入時載入歷史記錄

  const isReload = performance.getEntriesByType('navigation')[0]?.type === 'reload';

  const defaultWeights = {
    weightKeyword: 0.5,
    weightMultiUser: 0.3,
    weightEscalation: 0.2,
    weightConfigItem: 0.5,
    weightRoleComponent: 0.3,
    weightTimeCluster: 0.2
  };

  // ✅ 如果是重新整理，就重設成預設值
  if (isReload) {
    localStorage.setItem('customWeights', JSON.stringify(defaultWeights));
  }

  // ✅ 從 localStorage 撈出並填入欄位
  const storedWeights = JSON.parse(localStorage.getItem('customWeights') || '{}');
  for (const [id, val] of Object.entries(storedWeights)) {
    const input = document.getElementById(id);
    if (input && val !== undefined) input.value = val;
  }
  // ✅ 即時儲存使用者輸入的每個權重欄位

  const weightInputs = [
    'weightKeyword',
    'weightMultiUser',
    'weightEscalation',
    'weightConfigItem',
    'weightRoleComponent',
    'weightTimeCluster'
  ];
  const expectedTotal = 10.0;
  weightInputs.forEach(id => {
    const input = document.getElementById(id);
    if (input) {
      input.addEventListener('input', () => {
        const currentWeights = JSON.parse(localStorage.getItem('customWeights') || '{}');
        currentWeights[id] = parseFloat(input.value);
        localStorage.setItem('customWeights', JSON.stringify(currentWeights));
        updateWeightSum(); // ✅ 加這行讓畫面即時更新
      });
    }
  });

  pollKbStatus();  // 🔁 每頁載入後自動偵測
  // 初始化一次

  updateWeightSum();
}

// 頁面初始化設定
window.addEventListener('DOMContentLoaded', async () => {
  // 直接初始化主應用（系統檢查已移至獨立的 /status 頁面）
  await initializeMainApp();
});




// 監聽檔案輸入框的變更事件
document.getElementById('excelFile').addEventListener('change', function () {
  // 取得使用者選擇的檔案
  const file = this.files[0];
  // 取得顯示檔案資訊的 DOM 元素
  const info = document.getElementById('fileInfo');
  // 取得提交按鈕的 DOM 元素
  const submitBtn = document.getElementById('submitBtn'); // 👈 抓按鈕


  // 如果有選擇檔案
  if (file) {
    previewExcel(file)
    // 更新檔案資訊顯示區域，顯示檔案名稱
    info.innerText = `已選擇檔案：${file.name}`;
    // 啟用提交按鈕
    submitBtn.disabled = false; // ✅ 啟用按鈕
  } else {
    // 如果未選擇檔案，清空檔案資訊顯示區域
    info.innerText = '';
    // 禁用提交按鈕
    submitBtn.disabled = true;  // 🚫 關閉按鈕
  }
});



// 切換側邊欄的顯示狀態
function toggleSidebar() {
  document.body.classList.toggle('sidebar-collapsed'); // 切換側邊欄的樣式
  const toggleBtn = document.getElementById('sidebarToggle'); // 取得側邊欄切換按鈕
  if (!toggleBtn) {
    return;
  }
  toggleBtn.textContent = document.body.classList.contains('sidebar-collapsed') ? '→' : '←';
}

// 平滑滾動到指定的元素
function navigateTo(id) {
  const target = document.getElementById(id); // 取得目標元素
  if (target) {
    target.scrollIntoView({ behavior: 'smooth' }); // 平滑滾動到目標元素
  }
}

// 導航到不同的頁面
// 導航到不同的頁面，若知識庫建立中則中止跳轉
function navigateTo1(page) {
  console.log('[navigateTo1] called, page =', page, 'kbLocked =', window.kbLocked);
  // 如果知識庫正在建立，則顯示提示並中止跳轉
  if (window.kbLocked) {
    console.log('[navigateTo1] blocked navigation to', page);

    const modal = new bootstrap.Modal(document.getElementById('kbLockModal'));
    modal.show();
    return;
  }
  console.log('[navigateTo1] allowed navigation to', page);


  const paths = {
    upload: "/",
    result: "/result",
    history: "/history",
    cluster: "/generate_cluster",
    manual: "/manual_input",
    gpt_prompt: "/system_settings",
    chat: "/chat"
  };

  window.location.href = paths[page] || "/";
}

/**
 * 重設 UI 狀態，清空上一輪的分析結果與預覽
 */
function resetUIBeforeNewUpload() {
  const spinner = document.getElementById('spinner');
  const resultDiv = document.getElementById('result');
  const summaryBox = document.getElementById('summary');
  const previewTableWrapper = document.getElementById('previewTableWrapper');
  const previewTableArea = document.getElementById('previewTableArea');
  const fieldSelectorBlock = document.getElementById('fieldSelectorBlock');
  const progressFill = document.getElementById('progressFill');
  const progressPercent = document.getElementById('progressPercent');
  const progressContainer = document.getElementById('uploadProgress');

  // 1. 顯示 Loading
  if (spinner) spinner.style.display = 'block';

  // 2. 清空結果與摘要
  if (resultDiv) {
    resultDiv.innerHTML = '';
    resultDiv.style.display = 'none';
  }
  if (summaryBox) {
    summaryBox.innerHTML = '';
    summaryBox.style.display = 'none';
  }

  // 3. 清空 Excel 預覽
  if (previewTableWrapper) previewTableWrapper.innerHTML = '';
  if (previewTableArea) previewTableArea.style.display = 'none';

  // 4. 隱藏欄位選擇器
  if (fieldSelectorBlock) fieldSelectorBlock.style.display = 'none';

  // 5. 清除快取
  localStorage.removeItem('lastResult');

  // 6. 重置進度條
  if (progressFill) progressFill.style.width = '0%';
  if (progressPercent) progressPercent.innerText = '0%';
  if (progressContainer) progressContainer.style.display = 'block';
}


//------------------------------------------------------------------------------------

function showToast() {
  // 獲取 ID 為 'toast' 的 HTML 元素
  const toast = document.getElementById('toast');
  // 將該元素的顯示樣式設置為 'block'，使其可見
  toast.style.display = 'block';
  // 設置一個定時器，3 秒後將該元素的顯示樣式設置為 'none'，使其隱藏
  setTimeout(() => { toast.style.display = 'none'; }, 3000);
}

function hideToast() {
  const toast = document.getElementById('toast');
  toast.style.display = 'none';
}
let kbPolling = null;
let lastKbStatus = null; // 全域
let kbAnalysisTriggered = false;  // ✅ 分析是否真的啟動（新增這行）
window.kbLocked = false;  // 全域變數，true 時禁止跳頁



function showKbStatusBar() {
  const bar = document.getElementById("kbStatusBar");
  if (bar) bar.style.display = "flex";

  const submitBtn = document.getElementById("submitBtn");
  if (submitBtn) submitBtn.disabled = true;

  window.kbLocked = true;  // 🔒 鎖住跳頁
}

function hideKbStatusBar() {
  const bar = document.getElementById("kbStatusBar");
  if (bar) bar.style.display = "none";

  const submitBtn = document.getElementById("submitBtn");
  if (submitBtn) submitBtn.disabled = false;

  window.kbLocked = false; // 🔓 解鎖跳頁
}


function pollKbStatus() {
  if (!kbAnalysisTriggered) {
    console.log("⏹️ 未觸發分析，不執行輪詢");
    return;
  }

  if (kbPolling) clearInterval(kbPolling);

  window.kbBuilding = false;
  window.kbToastShown = false;
  lastKbStatus = null;

  kbPolling = setInterval(async () => {
    const res = await fetch(apiUrl('/kb-status'));
    const data = await res.json();
    const isBuilding = data.building;

    console.log("polling...", data);

    const wasBuilding = window.kbBuilding;
    window.kbBuilding = isBuilding;

    if (isBuilding) {
      if (!wasBuilding) {
        showKbStatusBar();
        window.kbToastShown = false;
      }
    } else {
      if (wasBuilding && !window.kbToastShown) {
        showToastMessage("✅ 知識庫已建立完成！", "success");
        const modal = new bootstrap.Modal(document.getElementById('kbFinishedModal'));
        modal.show();
        hideKbStatusBar();
        window.kbToastShown = true;
        clearInterval(kbPolling);
      }
    }
  }, 2000);
}



// 你可以在上傳、分析、或任何新檔案存檔事件後自動呼叫 onAnalyzeFinish()
function showPreview(item) {
  // 獲取 ID 為 'modalContent' 的 HTML 元素
  const modalContent = document.getElementById('modalContent');

  // 初始化一個 HTML 表格字符串，包含表格的起始標籤和樣式類名
  let html = `<table class="table table-bordered">`;
  // 遍歷傳入的 item 對象的每個鍵值對
  for (const key in item) {
    // 將每個鍵值對作為表格的一行，鍵作為表頭，值作為表格內容
    // 如果值為 null 或 undefined，則顯示 '—'
    html += `
        <tr>
          <th>${key}</th>
          <td>${item[key] ?? '—'}</td>
        </tr>
      `;
  }
  // 關閉表格標籤
  html += `</table>`;

  // 將生成的 HTML 表格內容插入到 modalContent 元素中
  modalContent.innerHTML = html;

  // 如果 previewModalInstance 尚未初始化，則創建一個新的 Bootstrap 模態框實例
  if (!previewModalInstance) {
    previewModalInstance = new bootstrap.Modal(document.getElementById('previewModal'), {
      backdrop: true, // 設置模態框背景可點擊
      keyboard: true // 允許使用鍵盤關閉模態框
    });
  }
  // 顯示模態框
  previewModalInstance.show();
}




document.addEventListener('DOMContentLoaded', function () {
  const clearAllBtn = document.getElementById('clearAllBtn');
  if (clearAllBtn) {
    clearAllBtn.onclick = async function () {
      if (!confirm("⚠️ 此操作將清空所有主要資料夾與重要檔案，確定執行？\n（不可復原！）")) return;
      clearAllBtn.disabled = true;
      clearAllBtn.innerText = "執行中…";
      // 這裡列出你 allowed_folders 的所有 key
      const folderKeys = [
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
        'kb_index',
        'kb_log',
        'kb_metadata',
        'kb_texts',
        'processed_files',
        'resultDB',
        'IncidentAnalysisDB'
      ];
      let allOk = true;
      let failKeys = [];
      for (let key of folderKeys) {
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
      if (allOk) {
        alert('✅ 所有資料夾與重要檔案已清空！');
        location.reload();
      } else {
        alert('⚠️ 有些路徑未成功清空（可能是不存在、已被清空或權限問題）：\n' + failKeys.join('\n'));
      }
      clearAllBtn.disabled = false;
      clearAllBtn.innerText = "🚨 一鍵清空所有資料夾與重要檔案";
    }
  }
});
