/**
 * System Settings JavaScript (iOS 2025 Redesign)
 */

// ==================== Global State ====================
let currentSentenceCategory = 'high_risk';
let currentSentences = [];
let currentPrompts = [];
let toastTimeout = null;

// ==================== Utility Functions ====================

/**
 * 顯示 iOS 風格的 Toast 彈窗通知
 * @param {string} message - 要顯示的訊息
 * @param {string} type - 類型: 'success' | 'warning' | 'error' | 'info'
 */
function showToast(message, type = 'info') {
  const toast = document.getElementById('settingsToast');
  if (!toast) return;

  // 清除之前的 timeout
  if (toastTimeout) {
    clearTimeout(toastTimeout);
    toastTimeout = null;
  }

  // 根據類型設定樣式
  let iconClass = '', bgColor = '', textColor = '', borderColor = '';
  
  switch (type) {
    case 'success':
      iconClass = 'bi-check-circle-fill';
      bgColor = 'rgba(232, 245, 233, 0.98)';
      textColor = '#2e7d32';
      borderColor = 'rgba(46, 125, 50, 0.2)';
      break;
    case 'warning':
      iconClass = 'bi-exclamation-triangle-fill';
      bgColor = 'rgba(255, 249, 196, 0.98)';
      textColor = '#f9a825';
      borderColor = 'rgba(249, 168, 37, 0.2)';
      break;
    case 'error':
      iconClass = 'bi-x-circle-fill';
      bgColor = 'rgba(255, 235, 238, 0.98)';
      textColor = '#c62828';
      borderColor = 'rgba(198, 40, 40, 0.2)';
      break;
    default:
      iconClass = 'bi-info-circle-fill';
      bgColor = 'rgba(230, 240, 255, 0.98)';
      textColor = '#1565c0';
      borderColor = 'rgba(21, 101, 192, 0.2)';
  }

  toast.innerHTML = `
    <div class="toast-content" style="
      background: ${bgColor};
      color: ${textColor};
      border: 1px solid ${borderColor};
      padding: 14px 24px;
      border-radius: 16px;
      font-weight: 600;
      font-size: 15px;
      display: flex;
      align-items: center;
      gap: 10px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.12);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      animation: toastSlideIn 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
    ">
      <i class="bi ${iconClass}" style="font-size: 1.25rem;"></i>
      <span>${message}</span>
    </div>
  `;

  toast.style.display = 'flex';

  // 3 秒後自動隱藏
  toastTimeout = setTimeout(() => {
    toast.style.display = 'none';
    toastTimeout = null;
  }, 3000);
}

// 保留舊的 showAlert 函式以兼容，但改為呼叫 showToast
function showAlert(message, type = 'info') {
  showToast(message, type);
}

function setLoading(elementId, isLoading) {
  const element = document.getElementById(elementId);
  if (!element) return;
  element.innerHTML = isLoading ? '<div class="text-center py-3 text-muted">載入中...</div>' : '';
}

function initStepperButtons() {
  document.querySelectorAll('.stepper-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const targetId = btn.getAttribute('data-target');
      const input = document.getElementById(targetId);
      if (!input) return;

      const isPlus = btn.classList.contains('plus');
      const step = parseFloat(input.getAttribute('step')) || 0.1;
      const min = parseFloat(input.getAttribute('min')) || 0;
      const max = parseFloat(input.getAttribute('max')) || 10;
      
      let val = parseFloat(input.value) || 0;
      
      if (isPlus) {
        val += step;
      } else {
        val -= step;
      }

      // Fix floating point precision
      val = Math.round(val * 10) / 10;

      if (val >= min && val <= max) {
        input.value = val;
        input.dispatchEvent(new Event('input'));
        input.dispatchEvent(new Event('change'));
      }
    });
  });
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ==================== Navigation Logic ====================
function initNavigation() {
  const tabBar = document.querySelector('.settings-tab-bar');
  const tabItems = document.querySelectorAll('.tab-item');
  const sections = document.querySelectorAll('.settings-section');
  const indicator = document.querySelector('.tab-bar-indicator');
  
  // 滾動閾值 - 超過這個值就切換到側邊欄模式
  const SCROLL_THRESHOLD = 200;
  let isSidebarMode = false;

  // Update indicator position (只在非側邊欄模式時生效)
  function updateIndicator(activeTab) {
    if (!indicator || !activeTab || isSidebarMode) return;
    
    const track = document.querySelector('.tab-bar-track');
    if (!track) return;
    
    const trackRect = track.getBoundingClientRect();
    const tabRect = activeTab.getBoundingClientRect();
    
    const offsetLeft = tabRect.left - trackRect.left - 2;
    indicator.style.width = `${tabRect.width}px`;
    indicator.style.transform = `translateX(${offsetLeft}px)`;
  }

  // 切換側邊欄模式
  function toggleSidebarMode(shouldBeSidebar) {
    if (shouldBeSidebar === isSidebarMode) return;
    
    isSidebarMode = shouldBeSidebar;
    
    if (shouldBeSidebar) {
      tabBar.classList.add('sidebar-mode');
    } else {
      tabBar.classList.remove('sidebar-mode');
      // 延遲更新 indicator 位置，等動畫完成
      setTimeout(() => {
        const activeTab = document.querySelector('.tab-item.active');
        updateIndicator(activeTab);
      }, 500);
    }
  }

  // Initialize indicator position
  const activeTab = document.querySelector('.tab-item.active');
  if (activeTab && indicator) {
    indicator.style.transition = 'none';
    updateIndicator(activeTab);
    requestAnimationFrame(() => {
      indicator.style.transition = '';
    });
  }

  // Smooth Scroll on click
  tabItems.forEach(item => {
    item.addEventListener('click', (e) => {
      e.preventDefault();
      const targetId = item.getAttribute('href').substring(1);
      const targetSection = document.getElementById(targetId);
      
      if (targetSection) {
        // Update active state
        tabItems.forEach(t => t.classList.remove('active'));
        item.classList.add('active');
        
        if (!isSidebarMode) {
          updateIndicator(item);
        }
        
        // 計算滾動位置（考慮側邊欄模式）
        const offset = isSidebarMode ? 100 : 200;
        window.scrollTo({
          top: targetSection.offsetTop - offset,
          behavior: 'smooth'
        });
      }
    });
  });

  // Scroll handler - 處理模式切換和 Scroll Spy
  let ticking = false;
  
  window.addEventListener('scroll', () => {
    if (!ticking) {
      requestAnimationFrame(() => {
        const scrollY = window.scrollY;
        
        // 檢查是否需要切換模式
        toggleSidebarMode(scrollY > SCROLL_THRESHOLD);
        
        // Scroll Spy - 更新當前 section
        let current = '';
        sections.forEach(section => {
          const sectionTop = section.offsetTop;
          const offset = isSidebarMode ? 150 : 200;
          if (scrollY >= sectionTop - offset) {
            current = section.getAttribute('id');
          }
        });

        tabItems.forEach(item => {
          const wasActive = item.classList.contains('active');
          item.classList.remove('active');
          
          if (item.getAttribute('href') === `#${current}`) {
            item.classList.add('active');
            
            // 只在非側邊欄模式且狀態改變時更新 indicator
            if (!isSidebarMode && !wasActive) {
              updateIndicator(item);
            }
          }
        });
        
        ticking = false;
      });
      
      ticking = true;
    }
  });

  // Update indicator on window resize
  window.addEventListener('resize', () => {
    if (!isSidebarMode) {
      const activeTab = document.querySelector('.tab-item.active');
      updateIndicator(activeTab);
    }
  });
}

// ==================== Section 1: Overall Weights ====================

async function loadOverallWeights() {
  try {
    const response = await fetch('/api/v2/config/weight');
    const data = await response.json();
    document.getElementById('severityWeight').value = data.severityWeight || 0.6;
    document.getElementById('frequencyWeight').value = data.frequencyWeight || 0.4;
    updateWeightSum();
  } catch (error) {
    console.error('Load overall weights error:', error);
  }
}

function updateWeightSum() {
  const severityWeight = parseFloat(document.getElementById('severityWeight').value) || 0;
  const frequencyWeight = parseFloat(document.getElementById('frequencyWeight').value) || 0;
  const sum = severityWeight + frequencyWeight;

  const sumValue = document.getElementById('weightSumValue');
  const sumIcon = document.getElementById('weightSumIcon');
  const alert = document.getElementById('weightAlert');
  const alertText = document.getElementById('weightAlertText');

  sumValue.textContent = sum.toFixed(2);

  const isValid = Math.abs(sum - 1.0) < 0.0001;

  if (isValid) {
    sumIcon.className = 'bi bi-check-circle-fill text-success';
    alert.style.display = 'none';
  } else {
    sumIcon.className = 'bi bi-exclamation-circle-fill text-danger';
    alert.style.display = 'block';
    alertText.textContent = `權重總和為 ${sum.toFixed(2)}，必須等於 1.0`;
  }
}

async function saveOverallWeights(event) {
  event.preventDefault();
  const severityWeight = parseFloat(document.getElementById('severityWeight').value);
  const frequencyWeight = parseFloat(document.getElementById('frequencyWeight').value);

  if (Math.abs((severityWeight + frequencyWeight) - 1.0) > 0.0001) {
    showAlert('權重總和必須為 1.0', 'warning');
    return;
  }

  try {
    const response = await fetch('/api/v2/config/weight', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ severityWeight, frequencyWeight })
    });
    if (response.ok) showAlert('總體權重已儲存', 'success');
    else showAlert('儲存失敗', 'danger');
  } catch (error) {
    showAlert('儲存失敗', 'danger');
  }
}

// ==================== Section 2: Risk Weights ====================

async function loadRiskWeights() {
  try {
    const response = await fetch('/api/v2/config/risk-weights');
    const data = await response.json();

    // Severity
    document.getElementById('keywordWeight').value = data.severity?.keyword || 5.0;
    document.getElementById('multiUserWeight').value = data.severity?.multi_user || 3.0;
    document.getElementById('escalationWeight').value = data.severity?.escalation || 2.0;

    // Frequency
    document.getElementById('configItemWeight').value = data.frequency?.component_freq || 5.0;
    document.getElementById('roleComponentWeight').value = data.frequency?.entity_freq || 3.0;
    document.getElementById('timeClusterWeight').value = data.frequency?.time_cluster || 2.0;
  } catch (error) {
    console.error('Load risk weights error:', error);
  }
}

async function saveRiskWeights(event) {
  event.preventDefault();
  const weights = {
    keyword: parseFloat(document.getElementById('keywordWeight').value),
    multi_user: parseFloat(document.getElementById('multiUserWeight').value),
    escalation: parseFloat(document.getElementById('escalationWeight').value),
    component_freq: parseFloat(document.getElementById('configItemWeight').value),
    entity_freq: parseFloat(document.getElementById('roleComponentWeight').value),
    time_cluster: parseFloat(document.getElementById('timeClusterWeight').value)
  };

  try {
    const response = await fetch('/api/v2/config/risk-weights', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(weights)
    });
    if (response.ok) showAlert('細項權重已儲存', 'success');
    else showAlert('儲存失敗', 'danger');
  } catch (error) {
    showAlert('儲存失敗', 'danger');
  }
}

// ==================== Section 3: Sentences ====================

async function loadSentences() {
  setLoading('sentenceList', true);
  try {
    const response = await fetch(`/api/v2/config/risk-sentences?category=${currentSentenceCategory}`);
    const data = await response.json();
    currentSentences = data.sentences || [];
    renderSentences();
  } catch (error) {
    console.error('Load sentences error:', error);
  }
}

function renderSentences() {
  const listElement = document.getElementById('sentenceList');
  const countElement = document.getElementById('sentenceCount');

  countElement.textContent = currentSentences.length;

  if (currentSentences.length === 0) {
    listElement.innerHTML = '<div class="text-center py-4 text-muted">尚無語句</div>';
    return;
  }

  listElement.innerHTML = currentSentences.map((sentence, index) => `
    <div class="list-item">
      <span>${escapeHtml(sentence)}</span>
      <div class="item-actions">
        <button class="action-btn" onclick="editSentence(${index})"><i class="bi bi-pencil"></i></button>
        <button class="action-btn delete" onclick="deleteSentence(${index})"><i class="bi bi-trash"></i></button>
      </div>
    </div>
  `).join('');
}

function changeSentenceCategory(category) {
  currentSentenceCategory = category;
  const titles = {
    'high_risk': '高風險語句列表',
    'escalate': '升級需求語句列表',
    'multi_user': '多用戶影響語句列表'
  };
  document.getElementById('sentenceListTitle').textContent = titles[category];
  loadSentences();
}

async function addSentence(event) {
  event.preventDefault();
  const input = document.getElementById('newSentence');
  const sentence = input.value.trim();
  if (!sentence) return;

  try {
    const response = await fetch('/api/v2/config/risk-sentences', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category: currentSentenceCategory, sentence })
    });
    if (response.ok) {
      showAlert('語句已新增', 'success');
      input.value = '';
      loadSentences();
    }
  } catch (error) {
    showAlert('新增失敗', 'danger');
  }
}

async function deleteSentence(index) {
  const sentence = currentSentences[index];
  if (!confirm('確定要刪除此語句嗎？')) return;

  try {
    const response = await fetch('/api/v2/config/risk-sentences', {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category: currentSentenceCategory, sentence })
    });
    if (response.ok) {
      loadSentences();
    }
  } catch (error) {
    showAlert('刪除失敗', 'danger');
  }
}

function editSentence(index) {
  const oldSentence = currentSentences[index];

  // 填入彈窗數據
  document.getElementById('editSentenceCategory').value = currentSentenceCategory;
  document.getElementById('editSentenceOldText').value = oldSentence;
  document.getElementById('editSentenceNewText').value = oldSentence;

  // 打開彈窗
  const modal = new bootstrap.Modal(document.getElementById('editSentenceModal'));
  modal.show();
}

async function saveSentenceEdit() {
  const category = document.getElementById('editSentenceCategory').value;
  const oldSentence = document.getElementById('editSentenceOldText').value;
  const newSentence = document.getElementById('editSentenceNewText').value.trim();

  if (!newSentence || newSentence === oldSentence) {
    bootstrap.Modal.getInstance(document.getElementById('editSentenceModal')).hide();
    return;
  }

  try {
    const response = await fetch('/api/v2/config/risk-sentences', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category, old_sentence: oldSentence, new_sentence: newSentence })
    });
    if (response.ok) {
      showAlert('語句已更新', 'success');
      bootstrap.Modal.getInstance(document.getElementById('editSentenceModal')).hide();
      loadSentences();
    } else {
      showAlert('更新失敗', 'danger');
    }
  } catch (error) {
    showAlert('更新失敗', 'danger');
  }
}

// ==================== Section 4: AI Models ====================

async function loadCurrentModelSettings() {
  try {
    const response = await fetch('/api/v2/gpt-prompt-map');
    const data = await response.json();

    // Set Select Values
    const setSelect = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.value = (val === 'custom' || !val) ? 'custom' : val;
    };

    setSelect('solutionModel', data.solution?.model);
    setSelect('summaryModel', data.summary?.model);

    handleModelSelectChange('solution');
    handleModelSelectChange('summary');
  } catch (error) {
    console.error('Load model settings error:', error);
  }
}

async function loadPrompts() {
  try {
    const response = await fetch('/api/v2/gpt-prompts');
    const data = await response.json();
    currentPrompts = data.prompts || [];

    // Populate Selects
    const options = currentPrompts.map(p => `<option value="${escapeHtml(p.name)}">${escapeHtml(p.name)}</option>`).join('');
    document.getElementById('solutionPrompt').innerHTML = options;
    document.getElementById('summaryPrompt').innerHTML = options;

    // Load Mapping to set selected prompts
    const mapRes = await fetch('/api/v2/gpt-prompt-map');
    const mapData = await mapRes.json();
    document.getElementById('solutionPrompt').value = mapData.solution?.prompt || '';
    document.getElementById('summaryPrompt').value = mapData.summary?.prompt || '';

    renderPrompts();
  } catch (error) {
    console.error('Load prompts error:', error);
  }
}

function renderPrompts() {
  const listElement = document.getElementById('promptList');
  if (currentPrompts.length === 0) {
    listElement.innerHTML = '<div class="text-center py-4 text-muted">尚無 Prompt</div>';
    return;
  }

  listElement.innerHTML = currentPrompts.map(prompt => `
    <div class="list-item">
      <div style="flex:1; min-width:0;">
        <div style="font-weight:500;">${escapeHtml(prompt.name)}</div>
        <div style="font-size:0.85rem; color:var(--ios-text-secondary); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(prompt.text)}</div>
      </div>
      <div class="item-actions">
        <button class="action-btn delete" onclick="deletePrompt('${escapeHtml(prompt.name)}')"><i class="bi bi-trash"></i></button>
      </div>
    </div>
  `).join('');
}

function handleModelSelectChange(type) {
  const select = document.getElementById(`${type}Model`);
  const customInput = document.getElementById(`${type}ModelCustom`);
  if (select.value === 'custom') customInput.classList.remove('d-none');
  else customInput.classList.add('d-none');
}

async function saveModelMapping(event) {
  event.preventDefault();
  const solutionModel = document.getElementById('solutionModel').value === 'custom'
    ? document.getElementById('solutionModelCustom').value
    : document.getElementById('solutionModel').value;

  const summaryModel = document.getElementById('summaryModel').value === 'custom'
    ? document.getElementById('summaryModelCustom').value
    : document.getElementById('summaryModel').value;

  const payload = {
    solution: { prompt: document.getElementById('solutionPrompt').value, model: solutionModel },
    summary: { prompt: document.getElementById('summaryPrompt').value, model: summaryModel }
  };

  try {
    const response = await fetch('/api/v2/gpt-prompt-map', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (response.ok) showAlert('模型設定已儲存', 'success');
    else showAlert('儲存失敗', 'danger');
  } catch (error) {
    showAlert('儲存失敗', 'danger');
  }
}

async function addPrompt(event) {
  event.preventDefault();
  const name = document.getElementById('newPromptName').value.trim();
  const text = document.getElementById('newPromptText').value.trim();
  if (!name || !text) return;

  try {
    const response = await fetch('/api/v2/gpt-prompts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt_name: name, prompt_text: text })
    });
    if (response.ok) {
      showAlert('Prompt 已新增', 'success');
      document.getElementById('newPromptName').value = '';
      document.getElementById('newPromptText').value = '';
      loadPrompts();
    }
  } catch (error) {
    showAlert('新增失敗', 'danger');
  }
}

async function deletePrompt(name) {
  if (!confirm(`確定要刪除 Prompt "${name}" 嗎？`)) return;
  try {
    const response = await fetch('/api/v2/gpt-prompts', {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt_name: name })
    });
    if (response.ok) loadPrompts();
  } catch (error) {
    showAlert('刪除失敗', 'danger');
  }
}

// ==================== Initialization ====================

document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initStepperButtons();
  loadOverallWeights();
  loadRiskWeights();
  loadSentences();
  loadPrompts();
  loadCurrentModelSettings();

  // Event Listeners
  document.getElementById('overallWeightsForm').addEventListener('submit', saveOverallWeights);
  document.getElementById('severityWeight').addEventListener('input', updateWeightSum);
  document.getElementById('frequencyWeight').addEventListener('input', updateWeightSum);

  document.getElementById('riskWeightsForm').addEventListener('submit', saveRiskWeights);

  document.getElementById('addSentenceForm').addEventListener('submit', addSentence);
  document.querySelectorAll('input[name="sentenceCategory"]').forEach(radio => {
    radio.addEventListener('change', (e) => changeSentenceCategory(e.target.value));
  });

  document.getElementById('modelMappingForm').addEventListener('submit', saveModelMapping);
  document.getElementById('solutionModel').addEventListener('change', () => handleModelSelectChange('solution'));
  document.getElementById('summaryModel').addEventListener('change', () => handleModelSelectChange('summary'));
  document.getElementById('addPromptForm').addEventListener('submit', addPrompt);

  // 編輯語句彈窗儲存按鈕
  document.getElementById('saveSentenceEditBtn').addEventListener('click', saveSentenceEdit);
});
