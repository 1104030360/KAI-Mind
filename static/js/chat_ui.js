



function renderMessage(content) {
  if (content.includes("<img")) return content;

  // 分段切割，遇到 code block 就特殊處理
  let parts = content.split(/```([^`]+)```/gs);
  // parts 會是 ["前文", "codeblock1", "中間文", "codeblock2", ...]
  for (let i = 0; i < parts.length; i++) {
    if (i % 2 === 0) {
      // 非 code block，正常處理
      parts[i] = parts[i]
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\n/g, "<br>");
    } else {
      // code block，本身就是多行，保留原始格式
      parts[i] = `<pre><code>${parts[i]}</code></pre>`;
    }
  }
  return parts.join("");
}

function scrollToBottom() {
  const box = document.getElementById("chatBox");
  if (box) {
    box.scrollTo({ top: box.scrollHeight, behavior: "smooth" });
  }
}

let chatHistory = JSON.parse(localStorage.getItem("chatHistory") || "[]");
const API_BASE = '/api/v2';
const apiUrl = (path) => `${API_BASE}${path}`;

// ==================== Provider/Model Selection Constants ====================

/**
 * Available models by provider
 * - auto: System auto-select with fallback
 * - ai_builder: Power Automate cloud LLM
 * - cloud_ollama: Cloud-hosted Ollama (ollama.com)
 * - local_ollama: Locally installed Ollama
 */
const PROVIDER_MODELS = {
  auto: [
    { value: 'auto', label: 'Auto-select (System Default)' }
  ],
  ai_builder: [
    { value: 'default', label: 'AI Builder Default' }
  ],
  cloud_ollama: [
    { value: 'gpt-oss:120b-cloud', label: 'GPT-OSS 120B (Recommended)' },
    { value: 'gpt-oss:20b-cloud', label: 'GPT-OSS 20B (Fast)' },
    { value: 'glm-4.6:cloud', label: 'GLM-4.6' },
    { value: 'deepseek-v3.1:671b-cloud', label: 'DeepSeek V3.1 671B' },
    { value: 'minimax-m2:cloud', label: 'MiniMax M2' },
    { value: 'kimi-k2:1t-cloud', label: 'Kimi K2 1T' },
    { value: 'gemini-3-pro-preview:latest', label: 'Gemini 3 Pro Preview' },
    { value: 'kimi-k2-thinking:cloud', label: 'Kimi K2 Thinking' },
    { value: 'cogito-2.1:671b-cloud', label: 'Cogito 2.1 671B' }
  ],
  local_ollama: [] // Dynamically populated from local Ollama API
};

/**
 * Chat state management for SSE and provider tracking
 */
const ChatState = {
  // Provider/Model preferences
  preferredProvider: localStorage.getItem('preferredProvider') || 'auto',
  preferredModel: localStorage.getItem('preferredModel') || 'auto',

  // Fallback status tracking
  isStreaming: false,
  fallbackChain: [],
  activeProvider: null,
  activeModel: null,

  // EventSource instance
  eventSource: null,

  // Save preferences to localStorage
  savePreferences() {
    localStorage.setItem('preferredProvider', this.preferredProvider);
    localStorage.setItem('preferredModel', this.preferredModel);
  }
};

/**
 * Multi-step status tracking state
 * Tracks individual steps for collapsible UI with hierarchical substep support
 */
const StepState = {
  // Map of step -> { status, providers: [{provider, status, message}], expanded, parentStep, isSubstep, substeps: [] }
  steps: new Map(),

  // Track if we're using multi-step mode (vs legacy 3-step)
  isMultiStepMode: false,

  // Throttle control for high event volume
  pendingUpdates: [],
  updateScheduled: false,

  // Main flow total steps (hardcoded: 4 main steps)
  mainFlowTotalSteps: 4,

  // Reset state for new query
  reset() {
    this.steps.clear();
    this.isMultiStepMode = false;
    this.pendingUpdates = [];
    this.updateScheduled = false;
  },

  // Get or create step entry
  getStep(stepId) {
    if (!this.steps.has(stepId)) {
      this.steps.set(stepId, {
        status: 'pending',
        label: stepId,
        index: 0,
        totalSteps: null,
        providers: [],
        expanded: false,
        parentStep: null,
        isSubstep: false,
        substeps: [],
        substepIndex: 0  // For substep numbering within parent
      });
    }
    return this.steps.get(stepId);
  },

  // Update step with new provider status (enhanced for hierarchical display)
  updateStep(stepId, stepLabel, stepIndex, totalSteps, provider, status, message, parentStep = null, isSubstep = false) {
    const step = this.getStep(stepId);
    step.label = stepLabel || stepId;
    step.parentStep = parentStep;
    step.isSubstep = isSubstep;

    // For substeps, track separately from main flow
    if (isSubstep && parentStep) {
      // Get or create parent step
      const parent = this.getStep(parentStep);

      // Add to parent's substeps list if not already there
      if (!parent.substeps.includes(stepId)) {
        parent.substeps.push(stepId);
        step.substepIndex = parent.substeps.length;
      }

      // Use substep index within parent
      step.index = step.substepIndex;
      step.totalSteps = totalSteps || parent.substeps.length;

      // Keep parent step as 'active' while substeps are processing
      if (status === 'trying' || status === 'active') {
        parent.status = 'active';
      }
    } else {
      // Main flow step
      step.index = stepIndex || step.index;
      step.totalSteps = this.mainFlowTotalSteps;  // Main flow always uses 4 total steps
    }

    // Determine overall step status
    if (status === 'step_failed') {
      step.status = 'failed';
    } else if (status === 'success') {
      step.status = 'success';
    } else if (status === 'trying' && step.status !== 'success' && step.status !== 'failed') {
      step.status = 'active';
    }

    // Track provider attempt (only if provider is specified)
    if (provider) {
      const existingProvider = step.providers.find(p => p.provider === provider);
      if (existingProvider) {
        existingProvider.status = status;
        existingProvider.message = message;
      } else {
        step.providers.push({ provider, status, message });
      }
    }

    return step;
  },

  // Check if all substeps of a parent are complete
  areAllSubstepsComplete(parentStepId) {
    const parent = this.steps.get(parentStepId);
    if (!parent || parent.substeps.length === 0) return false;

    return parent.substeps.every(substepId => {
      const substep = this.steps.get(substepId);
      return substep && (substep.status === 'success' || substep.status === 'failed');
    });
  }
};

// ==================== Provider/Model Utility Functions ====================

/**
 * Format file size for display
 */
function formatModelSize(bytes) {
  if (!bytes || bytes <= 0) return '';
  const gb = bytes / (1024 * 1024 * 1024);
  if (gb >= 1) return `${gb.toFixed(1)}GB`;
  const mb = bytes / (1024 * 1024);
  return `${mb.toFixed(0)}MB`;
}

/**
 * Fetch locally installed Ollama models
 */
async function fetchLocalOllamaModels() {
  try {
    const res = await fetch(apiUrl('/local-ollama/models'));
    const data = await res.json();

    if (data.status === 'success' && Array.isArray(data.models)) {
      PROVIDER_MODELS.local_ollama = data.models.map(m => ({
        value: m.name,
        label: m.size ? `${m.name} (${formatModelSize(m.size)})` : m.name
      }));

      // If no models found, add placeholder
      if (PROVIDER_MODELS.local_ollama.length === 0) {
        PROVIDER_MODELS.local_ollama = [
          { value: 'llama3.2:latest', label: 'Llama 3.2 (Not detected - install with: ollama pull llama3.2)' }
        ];
      }
    } else {
      // Fallback if API fails
      PROVIDER_MODELS.local_ollama = [
        { value: 'llama3.2:latest', label: 'Llama 3.2 (Default - Fallback)' }
      ];
    }
  } catch (e) {
    console.warn('[fetchLocalOllamaModels] Failed:', e);
    PROVIDER_MODELS.local_ollama = [
      { value: 'llama3.2:latest', label: 'Llama 3.2 (Default - API Error)' }
    ];
  }

  // Update model select if local_ollama is currently selected
  const providerSelect = document.getElementById('providerSelect');
  if (providerSelect && providerSelect.value === 'local_ollama') {
    updateModelOptions('local_ollama');
  }
}

/**
 * Update model dropdown based on selected provider
 */
function updateModelOptions(provider) {
  const modelSelect = document.getElementById('modelSelect');
  if (!modelSelect) return;

  const models = PROVIDER_MODELS[provider] || PROVIDER_MODELS.auto;

  modelSelect.innerHTML = '';
  models.forEach(m => {
    const opt = document.createElement('option');
    opt.value = m.value;
    opt.textContent = m.label;
    modelSelect.appendChild(opt);
  });

  // Restore saved model if it exists in the new list
  const savedModel = ChatState.preferredModel;
  const modelExists = models.some(m => m.value === savedModel);
  if (modelExists) {
    modelSelect.value = savedModel;
  } else {
    // Default to first option
    modelSelect.value = models[0]?.value || 'auto';
    ChatState.preferredModel = modelSelect.value;
  }
}

/**
 * Initialize provider/model selectors with saved preferences
 */
function initProviderModelSelectors() {
  const providerSelect = document.getElementById('providerSelect');
  const modelSelect = document.getElementById('modelSelect');

  if (!providerSelect || !modelSelect) return;

  // Restore saved provider
  providerSelect.value = ChatState.preferredProvider;
  updateModelOptions(ChatState.preferredProvider);

  // Provider change handler
  providerSelect.addEventListener('change', (e) => {
    const provider = e.target.value;
    ChatState.preferredProvider = provider;
    updateModelOptions(provider);
    ChatState.savePreferences();

    // Fetch local models if switching to local_ollama
    if (provider === 'local_ollama') {
      fetchLocalOllamaModels();
    }
  });

  // Model change handler
  modelSelect.addEventListener('change', (e) => {
    ChatState.preferredModel = e.target.value;
    ChatState.savePreferences();
  });

  // Initial fetch of local models (in background)
  fetchLocalOllamaModels();
}

// ==================== Fallback Status Bar Functions ====================

/**
 * Reset all status steps to pending state
 */
function resetStatusSteps() {
  const steps = document.querySelectorAll('.status-step');
  steps.forEach(step => {
    step.classList.remove('trying', 'success', 'failed', 'skipped');
  });
  const connectors = document.querySelectorAll('.status-connector');
  connectors.forEach(conn => {
    conn.classList.remove('active');
  });
}

/**
 * Update a specific status step
 * @param {string} provider - 'ai_builder' | 'cloud_ollama' | 'local_ollama'
 * @param {string} status - 'trying' | 'success' | 'failed' | 'skipped'
 */
function updateStatusStep(provider, status) {
  const step = document.getElementById(`step-${provider}`);
  if (!step) return;

  // Remove previous state classes
  step.classList.remove('trying', 'success', 'failed', 'skipped');
  step.classList.add(status);

  // Update connector to next step
  const connectorAfter = step.nextElementSibling;
  if (connectorAfter && connectorAfter.classList.contains('status-connector')) {
    if (status === 'success' || status === 'failed') {
      connectorAfter.classList.add('active');
    }
  }
}

/**
 * Show fallback status bar
 */
function showFallbackStatusBar() {
  const bar = document.getElementById('fallbackStatusBar');
  if (bar) {
    bar.style.display = 'flex';
    resetStatusSteps();
  }
}

/**
 * Hide fallback status bar with optional delay
 */
function hideFallbackStatusBar(delay = 0) {
  const bar = document.getElementById('fallbackStatusBar');
  if (bar) {
    if (delay > 0) {
      setTimeout(() => { bar.style.display = 'none'; }, delay);
    } else {
      bar.style.display = 'none';
    }
  }
}

/**
 * Update status message text
 */
function updateStatusMessage(message) {
  const msgEl = document.getElementById('statusMessage');
  if (msgEl) {
    msgEl.textContent = message;
  }
}

// ==================== Multi-Step Status Functions ====================

/**
 * Provider display labels
 */
const PROVIDER_LABELS = {
  ai_builder: 'AI Builder',
  cloud_ollama: 'Cloud Ollama',
  local_ollama: 'Local Ollama',
  ollama: 'Ollama'  // Generic fallback for agents using "ollama" as provider
};

/**
 * Create a step row element for the multi-step container
 * Supports hierarchical substep display with indentation (Phase 6.8)
 * @param {string} stepId - Step identifier
 * @param {object} stepData - Step state data
 */
function createStepRow(stepId, stepData) {
  const row = document.createElement('div');

  // Add substep class for indentation styling
  const substepClass = stepData.isSubstep ? 'substep' : '';
  row.className = `step-row ${stepData.status} ${substepClass}`.trim();
  row.id = `step-row-${stepId}`;
  row.dataset.stepId = stepId;
  row.dataset.isSubstep = stepData.isSubstep ? 'true' : 'false';
  row.dataset.parentStep = stepData.parentStep || '';

  // Status icon based on status
  const statusIcons = {
    pending: '○',
    active: '◐',
    success: '✓',
    failed: '✗'
  };
  const statusIcon = statusIcons[stepData.status] || '○';

  // For substeps, use tree-style prefix
  const substepPrefix = stepData.isSubstep ? '<span class="substep-prefix">├</span>' : '';

  // Build provider list HTML for detail section
  let providerListHtml = '';
  if (stepData.providers.length > 0) {
    providerListHtml = stepData.providers.map(p => {
      const providerLabel = PROVIDER_LABELS[p.provider] || p.provider;
      const statusClass = p.status === 'success' ? 'success' : (p.status === 'failed' ? 'failed' : 'trying');
      return `<div class="provider-item ${statusClass}">
        <span class="provider-name">${providerLabel}</span>
        <span class="provider-status">${p.status}</span>
      </div>`;
    }).join('');
  } else {
    providerListHtml = '<div class="provider-item">等待中...</div>';
  }

  // For parent steps with substeps, show substep count
  const hasSubsteps = stepData.substeps && stepData.substeps.length > 0;
  const substepCountHtml = hasSubsteps
    ? `<span class="substep-count">(${stepData.substeps.length} 子步驟)</span>`
    : '';

  row.innerHTML = `
    <div class="step-header" onclick="toggleStepDetail('${stepId}')">
      ${substepPrefix}
      <span class="step-icon">${statusIcon}</span>
      <span class="step-label">${stepData.label}</span>
      <span class="step-index">${stepData.index}/${stepData.totalSteps || '?'}</span>
      ${substepCountHtml}
      <span class="step-expand-icon">▼</span>
    </div>
    <div class="step-detail">
      <div class="provider-list">
        ${providerListHtml}
      </div>
    </div>
  `;

  return row;
}

/**
 * Update an existing step row with new data
 * Supports hierarchical substep display (Phase 6.8)
 * @param {string} stepId - Step identifier
 * @param {object} stepData - Step state data
 */
function updateStepRow(stepId, stepData) {
  const row = document.getElementById(`step-row-${stepId}`);
  if (!row) return;

  // Update status class, preserving substep class
  const substepClass = stepData.isSubstep ? 'substep' : '';
  row.className = `step-row ${stepData.status} ${substepClass}`.trim();
  if (stepData.expanded) {
    row.classList.add('expanded');
  }

  // Update status icon
  const statusIcons = {
    pending: '○',
    active: '◐',
    success: '✓',
    failed: '✗'
  };
  const iconEl = row.querySelector('.step-icon');
  if (iconEl) {
    iconEl.textContent = statusIcons[stepData.status] || '○';
  }

  // Update index display
  const indexEl = row.querySelector('.step-index');
  if (indexEl) {
    indexEl.textContent = `${stepData.index}/${stepData.totalSteps || '?'}`;
  }

  // Update substep count for parent steps
  const hasSubsteps = stepData.substeps && stepData.substeps.length > 0;
  let substepCountEl = row.querySelector('.substep-count');
  if (hasSubsteps) {
    if (!substepCountEl) {
      // Create substep count element
      substepCountEl = document.createElement('span');
      substepCountEl.className = 'substep-count';
      const indexEl = row.querySelector('.step-index');
      if (indexEl) {
        indexEl.parentNode.insertBefore(substepCountEl, indexEl.nextSibling);
      }
    }
    substepCountEl.textContent = `(${stepData.substeps.length} 子步驟)`;
  } else if (substepCountEl) {
    substepCountEl.remove();
  }

  // Update provider list
  const providerListEl = row.querySelector('.provider-list');
  if (providerListEl && stepData.providers.length > 0) {
    providerListEl.innerHTML = stepData.providers.map(p => {
      const providerLabel = PROVIDER_LABELS[p.provider] || p.provider;
      const statusClass = p.status === 'success' ? 'success' : (p.status === 'failed' ? 'failed' : 'trying');
      return `<div class="provider-item ${statusClass}">
        <span class="provider-name">${providerLabel}</span>
        <span class="provider-status">${p.status}</span>
      </div>`;
    }).join('');
  }
}

/**
 * Toggle step detail expand/collapse
 * @param {string} stepId - Step identifier
 */
function toggleStepDetail(stepId) {
  const row = document.getElementById(`step-row-${stepId}`);
  if (!row) return;

  const stepData = StepState.steps.get(stepId);
  if (stepData) {
    stepData.expanded = !stepData.expanded;
    row.classList.toggle('expanded', stepData.expanded);
  } else {
    row.classList.toggle('expanded');
  }
}

/**
 * Switch display mode between legacy and multi-step
 * @param {boolean} multiStep - true for multi-step mode
 */
function setStatusDisplayMode(multiStep) {
  const legacyTimeline = document.getElementById('legacyStatusTimeline');
  const stepsContainer = document.getElementById('stepsContainer');

  if (legacyTimeline && stepsContainer) {
    if (multiStep) {
      legacyTimeline.style.display = 'none';
      stepsContainer.style.display = 'block';
    } else {
      legacyTimeline.style.display = 'flex';
      stepsContainer.style.display = 'none';
    }
  }
}

/**
 * Clear multi-step container
 */
function clearStepsContainer() {
  const container = document.getElementById('stepsContainer');
  if (container) {
    container.innerHTML = '';
  }
}

/**
 * Handle status event - routes to legacy or multi-step display
 * Supports hierarchical substep display (Phase 6.8)
 * @param {object} data - Status event data from SSE
 */
function handleStatusEvent(data) {
  const { step, step_label, step_index, total_steps, provider, status, message, parent_step, is_substep } = data;

  // Determine display mode based on step info presence
  const hasStepInfo = step && step_index;

  if (hasStepInfo && !StepState.isMultiStepMode) {
    // Switch to multi-step mode
    StepState.isMultiStepMode = true;
    setStatusDisplayMode(true);
    clearStepsContainer();
  }

  if (StepState.isMultiStepMode && hasStepInfo) {
    // Multi-step mode: update step state and UI
    // Pass parent_step and is_substep for hierarchical display
    const stepData = StepState.updateStep(
      step, step_label, step_index, total_steps, provider, status, message, parent_step, is_substep
    );

    // Queue UI update (throttled)
    queueStepUIUpdate(step, stepData);

    // If this is a substep, also queue update for parent to refresh substep count
    if (is_substep && parent_step) {
      const parentData = StepState.getStep(parent_step);
      queueStepUIUpdate(parent_step, parentData);
    }
  } else {
    // Legacy mode: use original 3-step fallback display
    if (provider) {
      updateStatusStep(provider, status);
    }
  }

  // Always update status message
  updateStatusMessage(message);
}

/**
 * Queue a step UI update (throttled to prevent high-frequency DOM updates)
 * @param {string} stepId - Step identifier
 * @param {object} stepData - Step state data
 */
function queueStepUIUpdate(stepId, stepData) {
  // Add to pending updates (replacing any existing update for same step)
  const existingIndex = StepState.pendingUpdates.findIndex(u => u.stepId === stepId);
  if (existingIndex >= 0) {
    StepState.pendingUpdates[existingIndex] = { stepId, stepData: { ...stepData } };
  } else {
    StepState.pendingUpdates.push({ stepId, stepData: { ...stepData } });
  }

  // Schedule batch update if not already scheduled
  if (!StepState.updateScheduled) {
    StepState.updateScheduled = true;
    requestAnimationFrame(flushStepUIUpdates);
  }
}

/**
 * Flush all pending step UI updates in a single batch
 * Supports hierarchical substep insertion (Phase 6.8)
 */
function flushStepUIUpdates() {
  const container = document.getElementById('stepsContainer');
  if (!container) {
    StepState.updateScheduled = false;
    StepState.pendingUpdates = [];
    return;
  }

  // Process all pending updates
  const updates = [...StepState.pendingUpdates];
  StepState.pendingUpdates = [];
  StepState.updateScheduled = false;

  // Separate main steps and substeps, then sort appropriately
  const mainSteps = updates.filter(u => !u.stepData.isSubstep);
  const substeps = updates.filter(u => u.stepData.isSubstep);

  // Sort main steps by index
  mainSteps.sort((a, b) => (a.stepData.index || 0) - (b.stepData.index || 0));

  // Sort substeps by their substep index within parent
  substeps.sort((a, b) => (a.stepData.substepIndex || 0) - (b.stepData.substepIndex || 0));

  // Process main steps first
  mainSteps.forEach(({ stepId, stepData }) => {
    const existingRow = document.getElementById(`step-row-${stepId}`);
    if (existingRow) {
      updateStepRow(stepId, stepData);
    } else {
      const newRow = createStepRow(stepId, stepData);
      insertMainStepRow(container, newRow, stepData);
    }
  });

  // Process substeps - insert under their parent
  substeps.forEach(({ stepId, stepData }) => {
    const existingRow = document.getElementById(`step-row-${stepId}`);
    if (existingRow) {
      updateStepRow(stepId, stepData);
    } else {
      const newRow = createStepRow(stepId, stepData);
      insertSubstepRow(container, newRow, stepData);
    }
  });
}

/**
 * Insert a main step row in the correct position
 * @param {HTMLElement} container - The steps container
 * @param {HTMLElement} newRow - The new row element
 * @param {object} stepData - Step state data
 */
function insertMainStepRow(container, newRow, stepData) {
  let inserted = false;
  const rows = container.querySelectorAll('.step-row:not(.substep)');

  for (const row of rows) {
    const rowStepId = row.dataset.stepId;
    const rowStepData = StepState.steps.get(rowStepId);
    if (rowStepData && !rowStepData.isSubstep && stepData.index < rowStepData.index) {
      container.insertBefore(newRow, row);
      inserted = true;
      break;
    }
  }

  if (!inserted) {
    // Find the last main step or last substep of the last main step
    const allRows = container.querySelectorAll('.step-row');
    let lastMainStepIndex = -1;

    for (let i = 0; i < allRows.length; i++) {
      const row = allRows[i];
      const rowStepData = StepState.steps.get(row.dataset.stepId);
      if (rowStepData && !rowStepData.isSubstep) {
        if (rowStepData.index < stepData.index) {
          // Find the end of this main step's substeps
          let j = i + 1;
          while (j < allRows.length && allRows[j].dataset.isSubstep === 'true') {
            j++;
          }
          lastMainStepIndex = j;
        }
      }
    }

    if (lastMainStepIndex >= 0 && lastMainStepIndex < allRows.length) {
      container.insertBefore(newRow, allRows[lastMainStepIndex]);
    } else {
      container.appendChild(newRow);
    }
  }
}

/**
 * Insert a substep row under its parent step
 * @param {HTMLElement} container - The steps container
 * @param {HTMLElement} newRow - The new row element
 * @param {object} stepData - Step state data
 */
function insertSubstepRow(container, newRow, stepData) {
  const parentStepId = stepData.parentStep;
  const parentRow = document.getElementById(`step-row-${parentStepId}`);

  if (!parentRow) {
    // Parent not rendered yet, append at end
    container.appendChild(newRow);
    return;
  }

  // Find the correct position after the parent and existing substeps
  let insertAfter = parentRow;
  let nextSibling = parentRow.nextElementSibling;

  while (nextSibling) {
    const isSubstep = nextSibling.dataset.isSubstep === 'true';
    const siblingParent = nextSibling.dataset.parentStep;

    // Only consider substeps of the same parent
    if (isSubstep && siblingParent === parentStepId) {
      const siblingStepData = StepState.steps.get(nextSibling.dataset.stepId);
      if (siblingStepData && stepData.substepIndex < siblingStepData.substepIndex) {
        // Insert before this sibling
        container.insertBefore(newRow, nextSibling);
        return;
      }
      insertAfter = nextSibling;
    } else if (!isSubstep || siblingParent !== parentStepId) {
      // Reached a different main step or substep of different parent
      break;
    }

    nextSibling = nextSibling.nextElementSibling;
  }

  // Insert after the last substep (or after parent if no substeps yet)
  if (insertAfter.nextElementSibling) {
    container.insertBefore(newRow, insertAfter.nextElementSibling);
  } else {
    container.appendChild(newRow);
  }
}

// ==================== SSE Chat Functions ====================

/**
 * Send chat query using SSE for real-time fallback status
 */
function sendQueryWithSSE(query, chatId, chatTitle) {
  // Close any existing connection
  if (ChatState.eventSource) {
    ChatState.eventSource.close();
    ChatState.eventSource = null;
  }

  const params = new URLSearchParams({
    query: query,
    chat_id: chatId,
    chat_title: chatTitle || '',
    preferred_provider: ChatState.preferredProvider,
    preferred_model: ChatState.preferredModel
  });

  const eventSource = new EventSource(`${apiUrl('/chat/stream')}?${params}`);
  ChatState.eventSource = eventSource;
  ChatState.isStreaming = true;
  ChatState.fallbackChain = [];

  // Reset step state for new query
  StepState.reset();

  // Show status bar (start in legacy mode, may switch to multi-step)
  showFallbackStatusBar();
  setStatusDisplayMode(false);  // Start with legacy mode
  updateStatusMessage('準備中...');

  return new Promise((resolve, reject) => {
    // Handle status events
    eventSource.addEventListener('status', (e) => {
      try {
        const data = JSON.parse(e.data);

        // Use handleStatusEvent to route to correct display mode
        handleStatusEvent(data);

        // Track fallback chain
        ChatState.fallbackChain.push({
          provider: data.provider,
          status: data.status,
          step: data.step
        });
      } catch (err) {
        console.error('[SSE status] Parse error:', err);
      }
    });

    // Handle completion
    eventSource.addEventListener('complete', (e) => {
      try {
        const data = JSON.parse(e.data);
        ChatState.activeProvider = data.active_provider;
        ChatState.activeModel = data.active_model;

        // Handle case where all providers failed (active_provider is null)
        if (!data.active_provider && data.error_step) {
          // Update status message to indicate which step failed
          updateStatusMessage(`步驟「${data.error_step}」所有服務均失敗`);
          // Keep status bar visible longer for error visibility
          hideFallbackStatusBar(4000);
        } else {
          // Normal completion - hide after short delay
          hideFallbackStatusBar(2000);
        }

        // Cleanup
        eventSource.close();
        ChatState.eventSource = null;
        ChatState.isStreaming = false;

        resolve({
          answer: data.answer,
          sources: data.sources || [],
          chat_id: data.chat_id,
          activeProvider: data.active_provider,
          activeModel: data.active_model,
          errorStep: data.error_step
        });
      } catch (err) {
        console.error('[SSE complete] Parse error:', err);
        reject(err);
      }
    });

    // Handle errors
    eventSource.addEventListener('error', (e) => {
      let errorMessage = '連線錯誤';
      try {
        if (e.data) {
          const data = JSON.parse(e.data);
          errorMessage = data.message || data.error || errorMessage;
        }
      } catch {
        // Use default error message
      }

      eventSource.close();
      ChatState.eventSource = null;
      ChatState.isStreaming = false;
      hideFallbackStatusBar();

      reject(new Error(errorMessage));
    });

    // Handle connection error
    eventSource.onerror = (e) => {
      if (eventSource.readyState === EventSource.CLOSED) {
        // Connection was closed normally, might be handled by 'complete' event
        return;
      }

      eventSource.close();
      ChatState.eventSource = null;
      ChatState.isStreaming = false;
      hideFallbackStatusBar();

      reject(new Error('SSE 連線中斷'));
    };
  });
}

/**
 * Render provider badge for bot messages
 */
function renderProviderBadge(provider, model) {
  if (!provider || provider === 'unknown') return '';

  const providerLabels = {
    ai_builder: 'AI Builder',
    cloud_ollama: 'Cloud Ollama',
    local_ollama: 'Local Ollama'
  };

  const providerLabel = providerLabels[provider] || provider;
  const modelLabel = model && model !== 'unknown' ? ` / ${model}` : '';

  return `<span class="provider-badge provider-${provider}">${providerLabel}${modelLabel}</span>`;
}

// Toast helpers
let toastHideTimer = null;
let toastCleanupTimer = null;

function showToastMessage(message, type = "info") {
  const toast = document.getElementById("chatToast");
  if (!toast) return;

  const palette = {
    success: { bg: "#e8f5e9", color: "#2e7d32", border: "#a5d6a7" },
    warning: { bg: "#fff8e1", color: "#f57c00", border: "#ffd180" },
    error: { bg: "#ffebee", color: "#c62828", border: "#ef9a9a" },
    info: { bg: "#e3f2fd", color: "#1565c0", border: "#90caf9" }
  };

  const paletteKey = palette[type] ? type : "info";
  const style = palette[paletteKey];

  toast.className = "chat-toast";
  toast.classList.add(`chat-toast-${paletteKey}`);
  toast.style.setProperty("--toast-bg", style.bg);
  toast.style.setProperty("--toast-color", style.color);
  toast.style.setProperty("--toast-border", style.border);
  toast.textContent = message;

  if (toastHideTimer) clearTimeout(toastHideTimer);
  if (toastCleanupTimer) clearTimeout(toastCleanupTimer);

  toast.style.display = "flex";
  toast.classList.remove("show");
  void toast.offsetWidth; // restart transition
  toast.classList.add("show");

  toastHideTimer = setTimeout(() => {
    toast.classList.remove("show");
    toastCleanupTimer = setTimeout(() => {
      toast.style.display = "none";
    }, 220);
  }, 2600);
}

/**
 * Validate session title
 */
function validateSessionTitle(title) {
  const errors = [];

  if (!title || !title.trim()) {
    errors.push("標題不能為空");
    return { valid: false, errors: errors };
  }

  title = title.trim();

  // Check length
  if (title.length > 100) {
    errors.push(`標題長度不可超過 100 字（目前 ${title.length} 字）`);
  }

  // Check special characters
  const invalidCharsPattern = /[\/\\:*?"<>|]/g;
  const matches = title.match(invalidCharsPattern);
  if (matches) {
    const uniqueChars = [...new Set(matches)].join(', ');
    errors.push(`標題不可包含特殊字元: ${uniqueChars}`);
  }

  return {
    valid: errors.length === 0,
    errors: errors
  };
}

function showValidationErrors(errors) {
  const errorMsg = errors.join('\n');
  alert(`標題驗證失敗:\n\n${errorMsg}`);
}

// ==================== 會話列表分頁與搜尋 ====================

let currentPage = 1;
let totalPages = 1;
const pageSize = 20;

async function loadSessionList(page = 1) {
  const titleFilter = document.getElementById('historySearchInput')?.value.trim() || '';
  const dateStart = document.getElementById('dateStartFilter')?.value || '';
  const dateEnd = document.getElementById('dateEndFilter')?.value || '';

  const params = new URLSearchParams({
    page: page,
    page_size: pageSize,
    ...(titleFilter && { title: titleFilter }),
    ...(dateStart && { date_start: dateStart }),
    ...(dateEnd && { date_end: dateEnd })
  });

  const listUI = document.getElementById('historyListUI');
  if (!listUI) return;

  listUI.innerHTML = `<li class="list-group-item">載入中...</li>`;

  try {
    const res = await fetch(`${apiUrl('/chat/sessions')}?${params}`);
    const payload = await res.json();

    if (!res.ok || payload.error) {
      listUI.innerHTML = `<li class="list-group-item text-warning">載入失敗：${payload.error || '未知錯誤'}</li>`;
      showToastMessage(payload.error || "載入歷史失敗", "error");
      return;
    }

    const sessions = payload.sessions || [];
    const pagination = payload.pagination || {};

    // Update pagination info
    currentPage = pagination.current_page || 1;
    totalPages = pagination.total_pages || 1;

    const currentPageEl = document.getElementById('currentPageNum');
    const totalPagesEl = document.getElementById('totalPagesNum');
    const prevBtn = document.getElementById('prevPageBtn');
    const nextBtn = document.getElementById('nextPageBtn');

    if (currentPageEl) currentPageEl.textContent = currentPage;
    if (totalPagesEl) totalPagesEl.textContent = totalPages;
    if (prevBtn) prevBtn.disabled = (currentPage <= 1);
    if (nextBtn) nextBtn.disabled = (currentPage >= totalPages);

    // Render session list
    if (sessions.length === 0) {
      listUI.innerHTML = `<li class="list-group-item text-muted">無符合條件的歷史紀錄</li>`;
      return;
    }

    listUI.innerHTML = "";
    sessions.forEach(item => {
      const li = document.createElement("li");
      li.className = "list-group-item";
      const lastTime = item.last_message_time ? new Date(item.last_message_time).toLocaleString() : "—";
      const title = item.title || "（無標題）";
      const subtitle = `${lastTime} · ${item.message_count || 0} 則訊息`;

      // Updated HTML structure for list item
      li.innerHTML = `
        <div class="d-flex justify-content-between align-items-start">
          <div class="history-click-target" style="cursor: pointer; flex: 1;">
            <span class="history-item-title">${title}</span>
            <span class="history-item-meta">${subtitle}</span>
          </div>
          <div class="dropdown">
            <button class="btn btn-sm btn-link text-muted dropdown-toggle dropdown-toggle-no-caret"
                    type="button" data-bs-toggle="dropdown">⋯</button>
            <ul class="dropdown-menu dropdown-menu-end">
              <li><a class="dropdown-item rename-btn" href="#">編輯標題</a></li>
              <li><a class="dropdown-item text-danger delete-btn" href="#">刪除話題</a></li>
            </ul>
          </div>
        </div>
      `;

      // Bind event handlers
      bindSessionEvents(li, item);
      listUI.appendChild(li);
    });

    listUI.dataset.loaded = "true";

  } catch (err) {
    listUI.innerHTML = `<li class="list-group-item text-danger">載入失敗：${err.message}</li>`;
    console.error("[載入歷史錯誤]", err);
    showToastMessage(`載入歷史失敗：${err.message}`, "error");
  }
}

function bindSessionEvents(li, item) {
  // Click to load session
  const clickTarget = li.querySelector(".history-click-target");
  if (clickTarget) {
    clickTarget.onclick = async () => {
      const res = await fetch(`${apiUrl('/chat-history')}/${item.id}`);
      const json = await res.json();
      chatHistory = json.history || [];
      localStorage.setItem("chatHistory", JSON.stringify(chatHistory));
      localStorage.setItem("currentChatId", json.id);

      document.querySelectorAll('#historyListUI .list-group-item').forEach(el => el.classList.remove('active'));
      li.classList.add('active');

      const box = document.getElementById("chatBox");
      box.innerHTML = "";

      // Remove empty state if present
      const emptyState = box.querySelector('.empty-chat-state');
      if (emptyState) emptyState.remove();

      chatHistory.forEach(entry => {
        const div = document.createElement("div");
        div.className = "msg " + (entry.role === "user" ? "user" : "bot");
        div.innerHTML = `${renderMessage(entry.content)}<span class="timestamp">${new Date().toLocaleTimeString()}</span>`;
        box.appendChild(div);
      });
      scrollToBottom();
    };
  }

  // Rename button
  const renameBtn = li.querySelector(".rename-btn");
  if (renameBtn) {
    renameBtn.onclick = async () => {
      const newTitle = prompt("輸入新的話題名稱", item.title || item.id);
      if (!newTitle) return;

      const validation = validateSessionTitle(newTitle);
      if (!validation.valid) {
        showValidationErrors(validation.errors);
        return;
      }

      try {
        const res = await fetch(apiUrl('/rename-chat'), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ chat_id: item.id, new_title: newTitle })
        });
        const result = await res.json();
        if (res.ok && (result.status === 'success' || result.success)) {
          loadSessionList(currentPage);
          showToastMessage("標題已更新", "success");
        } else {
          showToastMessage("無法更新標題：" + (result.message || "未知錯誤"), "error");
        }
      } catch (err) {
        showToastMessage("發送錯誤：" + err.message, "error");
      }
    };
  }

  // Delete button
  const deleteBtn = li.querySelector(".delete-btn");
  if (deleteBtn) {
    deleteBtn.onclick = () => {
      const itemTitle = item.title || item.id;
      if (confirm(`確定要刪除話題「${itemTitle}」嗎？\n此操作無法復原。`)) {
        fetch(`${apiUrl('/delete-chat')}/${item.id}`, { method: "DELETE" })
          .then(res => res.json())
          .then(result => {
            if (result.status === 'success' || result.success) {
              loadSessionList(currentPage);
              showToastMessage("話題已刪除", "success");
            } else {
              showToastMessage("刪除失敗：" + (result.message || "未知錯誤"), "error");
            }
          })
          .catch(err => showToastMessage("刪除失敗：" + err.message, "error"));
      }
    };
  }
}

// ==================== DOM Ready & Event Listeners ====================

window.addEventListener("DOMContentLoaded", () => {

  const DEFAULT_SIDEBAR_WIDTH = 420;
  let lastSidebarWidth = DEFAULT_SIDEBAR_WIDTH;

  const chatInput = document.getElementById("chatInput");

  if (chatInput) {
    chatInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        document.getElementById("chatForm").requestSubmit();
      }
    });

    // Auto-resize textarea
    chatInput.addEventListener("input", () => {
      chatInput.style.height = "auto";
      chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
    });
  }

  // Sidebar Toggle
  const sidebarToggle = document.getElementById("showHistoryBtn");
  const mobileToggle = document.getElementById("mobileSidebarToggle");
  const sidebar = document.getElementById("chatHistorySidebar");

  const setSidebarState = (collapsed) => {
    if (!sidebar) return;
    if (collapsed) {
      const currentWidth = parseInt(getComputedStyle(sidebar).width, 10);
      if (!Number.isNaN(currentWidth) && currentWidth > 60) {
        lastSidebarWidth = currentWidth;
      }
      sidebar.classList.add("sidebar-collapsed");
      sidebar.classList.remove("sidebar-expanded");
      sidebar.style.width = "56px";
    } else {
      sidebar.classList.remove("sidebar-collapsed");
      sidebar.classList.add("sidebar-expanded");
      sidebar.style.width = `${lastSidebarWidth || DEFAULT_SIDEBAR_WIDTH}px`;
    }
  };

  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", () => {
      setSidebarState(!sidebar.classList.contains("sidebar-collapsed"));
    });
  }

  if (mobileToggle && sidebar) {
    mobileToggle.addEventListener("click", () => {
      sidebar.classList.toggle("active"); // For mobile slide-in
    });
  }

  // Sidebar Resizer Logic
  const resizer = document.getElementById("sidebarResizer");
  if (resizer && sidebar) {
    let isResizing = false;
    let startX, startWidth;

    resizer.addEventListener("mousedown", (e) => {
      isResizing = true;
      startX = e.clientX;
      const computed = parseInt(document.defaultView.getComputedStyle(sidebar).width, 10);
      startWidth = (!Number.isNaN(computed) && computed > 0) ? computed : (lastSidebarWidth || DEFAULT_SIDEBAR_WIDTH);
      resizer.classList.add("active");
      sidebar.classList.add("resizing"); // Disable transition
      document.body.style.cursor = "col-resize"; // Force cursor globally
      e.preventDefault(); // Prevent text selection
    });

    document.addEventListener("mousemove", (e) => {
      if (!isResizing) return;
      const dx = e.clientX - startX;
      const newWidth = startWidth + dx;

      // Constraints
      if (newWidth > 150 && newWidth < 600) {
        sidebar.style.width = `${newWidth}px`;
        lastSidebarWidth = newWidth;
        sidebar.classList.remove("sidebar-collapsed");
        sidebar.classList.add("sidebar-expanded");
      }
    });

    document.addEventListener("mouseup", () => {
      if (isResizing) {
        isResizing = false;
        resizer.classList.remove("active");
        sidebar.classList.remove("resizing"); // Re-enable transition
        document.body.style.cursor = ""; // Reset cursor
      }
    });
  }

  // UPDATED: Explicitly set initial sidebar width on page load
  if (sidebar && sidebar.classList.contains('sidebar-expanded')) {
    sidebar.style.width = `${DEFAULT_SIDEBAR_WIDTH}px`;
  }

  // Initial Load
  createNewChatSession();
  loadSessionList(1);

  // Initialize provider/model selectors
  initProviderModelSelectors();

  // NEW: Initialize new UI components
  initNewChatButton();
  initModelSelectorDropdown();
  updateModelDisplay(); // Initial render

  // ==================== Pagination Event Listeners ====================
  const prevPageBtn = document.getElementById('prevPageBtn');
  const nextPageBtn = document.getElementById('nextPageBtn');
  const applyFilterBtn = document.getElementById('applyFilterBtn');

  if (prevPageBtn) {
    prevPageBtn.addEventListener('click', () => {
      if (currentPage > 1) {
        loadSessionList(currentPage - 1);
      }
    });
  }

  if (nextPageBtn) {
    nextPageBtn.addEventListener('click', () => {
      if (currentPage < totalPages) {
        loadSessionList(currentPage + 1);
      }
    });
  }

  if (applyFilterBtn) {
    applyFilterBtn.addEventListener('click', () => {
      loadSessionList(1); // Reset to page 1 when applying filters
    });
  }

  // Also trigger filter on Enter key in search input
  const searchInput = document.getElementById('historySearchInput');
  if (searchInput) {
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        loadSessionList(1);
      }
    });
  }
});

// Clear Chat
document.getElementById("clearChatBtn")?.addEventListener("click", () => {
  if (confirm("你確定要清空當前聊天紀錄？此操作無法復原。")) {
    localStorage.removeItem("chatHistory");
    chatHistory = [];
    const box = document.getElementById("chatBox");
    if (box) {
      box.innerHTML = `
        <div class="empty-chat-state">
          <div class="empty-icon">👋</div>
          <h3>歡迎使用離線助手</h3>
          <p>請在下方輸入訊息開始對話，或從左側選擇歷史紀錄。</p>
        </div>`;
    }
    showToastMessage("聊天紀錄已清空", "success");
  }
});

function createNewChatSession() {
  const now = new Date();
  const random = Math.random().toString(36).substring(2, 6);
  const id = now.toISOString().slice(0, 16).replace(/[-:T]/g, "") + "_" + random + "_chat";

  localStorage.setItem("currentChatId", id);
  localStorage.setItem("chatHistory", JSON.stringify([]));

  const box = document.getElementById("chatBox");
  if (box) {
    // Keep empty state visible initially
    if (!box.querySelector('.empty-chat-state')) {
      box.innerHTML = `
            <div class="empty-chat-state">
              <div class="empty-icon">👋</div>
              <h3>歡迎使用離線助手</h3>
              <p>請在下方輸入訊息開始對話，或從左側選擇歷史紀錄。</p>
            </div>`;
    }
  }

  const listUI = document.getElementById("historyListUI");
  if (listUI) listUI.querySelectorAll(".list-group-item").forEach(el => el.classList.remove("active"));
}

// Chat Form Submit
let isTyping = false;
let typingInterval = null;
let tempReply = "";

document.getElementById("chatForm")?.addEventListener("submit", async (e) => {
  e.preventDefault();

  const input = document.getElementById("chatInput");
  const msg = input.value.trim();
  const submitBtn = document.getElementById("submitBtn");

  if (!msg) return;

  // Prevent double submission during streaming
  if (ChatState.isStreaming) {
    showToastMessage("請等待目前查詢完成", "warning");
    return;
  }

  // Remove empty state
  const box = document.getElementById("chatBox");
  const emptyState = box.querySelector('.empty-chat-state');
  if (emptyState) emptyState.remove();

  // Disable UI
  submitBtn.disabled = true;
  input.disabled = true;

  // User Message
  const timestamp = new Date().toLocaleTimeString();
  const userMsg = document.createElement("div");
  userMsg.className = "msg user";
  userMsg.innerHTML = `${renderMessage(msg)}<span class="timestamp">${timestamp}</span>`;
  box.appendChild(userMsg);
  input.value = "";
  input.style.height = "auto"; // Reset height

  // Typing Indicator
  const typingIndicator = document.createElement("div");
  typingIndicator.className = "msg bot";
  typingIndicator.innerHTML = `<div class="typing-indicator"><span></span><span></span><span></span></div>`;
  box.appendChild(typingIndicator);
  scrollToBottom();

  chatHistory.push({ role: "user", content: msg });
  isTyping = true;

  try {
    const chatId = localStorage.getItem("currentChatId");

    // Use SSE for real-time fallback status
    const result = await sendQueryWithSSE(msg, chatId, chatId);

    typingIndicator.remove();

    const reply = result.answer || "⚠️ 回應失敗";

    // Bot Message Container with provider badge
    const botMsg = document.createElement("div");
    botMsg.className = "msg bot";
    const providerBadge = renderProviderBadge(result.activeProvider, result.activeModel);
    botMsg.innerHTML = `
      <div class="bot-message-content">
        <span class="message-text">${renderMessage(reply)}</span>
        ${providerBadge}
      </div>
      <span class="timestamp">${timestamp}</span>
    `;
    box.appendChild(botMsg);

    chatHistory.push({ role: "assistant", content: reply });
    localStorage.setItem("chatHistory", JSON.stringify(chatHistory));
    scrollToBottom();

    submitBtn.disabled = false;
    input.disabled = false;
    input.focus();
    isTyping = false;

  } catch (err) {
    typingIndicator.remove();

    // Show error message
    const errorMsg = document.createElement("div");
    errorMsg.className = "msg bot error";
    errorMsg.innerHTML = `<span class="message-text">⚠️ 錯誤：${err.message}</span><span class="timestamp">${timestamp}</span>`;
    box.appendChild(errorMsg);
    showToastMessage(`送出失敗：${err.message}`, "error");

    submitBtn.disabled = false;
    input.disabled = false;
    isTyping = false;
  }
});

// ==================== NEW: New Chat Button Logic ====================
function initNewChatButton() {
  const newChatBtn = document.getElementById("newChatBtn");
  if (newChatBtn) {
    newChatBtn.addEventListener("click", () => {
      // Confirm if there's an active chat with messages
      if (chatHistory.length > 0 && !confirm("建立新對話將會清空目前畫面上的訊息，確定嗎？")) {
        return;
      }
      createNewChatSession();
      showToastMessage("已建立新對話", "success");
    });
  }
}

// ==================== NEW: Model Selector Dropdown Logic ====================
function initModelSelectorDropdown() {
  const trigger = document.getElementById("modelSelectorTrigger");
  const dropdown = document.getElementById("modelDropdown");
  const content = document.getElementById("modelDropdownContent");

  if (!trigger || !dropdown || !content) return;

  // Toggle Dropdown
  trigger.addEventListener("click", (e) => {
    e.stopPropagation();
    const isActive = trigger.classList.contains("active");

    if (isActive) {
      closeDropdown();
    } else {
      openDropdown();
    }
  });

  // Close when clicking outside
  document.addEventListener("click", (e) => {
    if (!trigger.contains(e.target)) {
      closeDropdown();
    }
  });

  // Close on ESC
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeDropdown();
    }
  });

  function openDropdown() {
    renderProviderList();
    trigger.classList.add("active");
  }

  function closeDropdown() {
    trigger.classList.remove("active");
  }

  function renderProviderList() {
    content.innerHTML = "";

    // Providers from PROVIDER_MODELS constant
    const providers = [
      { key: 'auto', label: 'Auto (Fallback)', icon: 'bi-magic' },
      { key: 'ai_builder', label: 'AI Builder', icon: 'bi-robot' },
      { key: 'cloud_ollama', label: 'Cloud Ollama', icon: 'bi-cloud' },
      { key: 'local_ollama', label: 'Local Ollama', icon: 'bi-hdd' }
    ];

    providers.forEach(p => {
      const isSelected = ChatState.preferredProvider === p.key;
      const item = document.createElement("div");
      item.className = `dropdown-item ${isSelected ? 'selected' : ''}`;
      item.innerHTML = `
        <div class="d-flex align-items-center gap-2">
          <i class="bi ${p.icon}"></i>
          <span>${p.label}</span>
        </div>
        <i class="bi bi-check-lg item-check"></i>
      `;

      item.onclick = (e) => {
        e.stopPropagation();
        if (p.key === 'auto' || p.key === 'ai_builder') {
          // These have simple models or just default
          selectProvider(p.key);
          // Auto-select first model (usually default or auto)
          const models = PROVIDER_MODELS[p.key] || [];
          if (models.length > 0) {
            selectModel(models[0].value);
          }
          closeDropdown();
        } else {
          // Show models for this provider
          renderModelList(p.key);
        }
      };
      content.appendChild(item);
    });
  }

  function renderModelList(providerKey) {
    content.innerHTML = "";

    // Header to go back
    const header = document.createElement("div");
    header.className = "model-list-header";
    header.innerHTML = `<i class="bi bi-chevron-left"></i> Back to Providers`;
    header.onclick = (e) => {
      e.stopPropagation();
      renderProviderList();
    };
    content.appendChild(header);

    const models = PROVIDER_MODELS[providerKey] || [];

    if (models.length === 0) {
      content.innerHTML += `<div class="p-3 text-muted text-center small">No models available</div>`;
      return;
    }

    models.forEach(m => {
      const isSelected = ChatState.preferredModel === m.value;
      const item = document.createElement("div");
      item.className = `dropdown-item ${isSelected ? 'selected' : ''}`;
      item.innerHTML = `
        <span>${m.label}</span>
        <i class="bi bi-check-lg item-check"></i>
      `;

      item.onclick = (e) => {
        e.stopPropagation();
        selectProvider(providerKey);
        selectModel(m.value);
        closeDropdown();
      };
      content.appendChild(item);
    });
  }

  function selectProvider(provider) {
    ChatState.preferredProvider = provider;
    // Sync with hidden select
    const select = document.getElementById("providerSelect");
    if (select) {
      select.value = provider;
      select.dispatchEvent(new Event('change'));
    }
    updateModelDisplay();
  }

  function selectModel(model) {
    ChatState.preferredModel = model;
    // Sync with hidden select
    const select = document.getElementById("modelSelect");
    if (select) {
      select.value = model;
      select.dispatchEvent(new Event('change'));
    }
    updateModelDisplay();
  }
}

// Update the header text display
function updateModelDisplay() {
  const displayEl = document.getElementById("currentModelDisplay");
  if (!displayEl) return;

  const providerLabels = {
    auto: 'Offline Copilot',
    ai_builder: 'AI Builder',
    cloud_ollama: 'Cloud Ollama',
    local_ollama: 'Local Ollama'
  };

  const pLabel = providerLabels[ChatState.preferredProvider] || 'Offline Copilot';

  // Find model label
  let mLabel = 'Auto';
  const models = PROVIDER_MODELS[ChatState.preferredProvider] || [];
  const modelObj = models.find(m => m.value === ChatState.preferredModel);
  if (modelObj) {
    mLabel = modelObj.label.split('(')[0].trim(); // Simplify label
  }

  displayEl.innerHTML = `${pLabel} <span class="model-subtitle">· ${mLabel}</span>`;
}
