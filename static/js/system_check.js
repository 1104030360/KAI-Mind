/**
 * System Check Module
 * 系統資源檢查模組
 *
 * Handles:
 * - Browser compatibility check
 * - Backend connectivity check
 * - Database health check
 * - Knowledge base status check
 * - Storage directory check
 *
 * Following the plan:
 * - Session-based trigger (sessionStorage)
 * - Skip button only for non-required failures
 * - AI service is non-required
 */

// ==================== Constants ====================

const SYSTEM_CHECK_KEY = 'kai_mind_system_checked';
const HEALTH_API_URL = '/api/v2/health';
const STARTUP_API_URL = '/api/v2/startup/status';

// Initialization section items (backend startup status)
const INITIALIZATION_ITEMS = [
  { id: 'config', label: '配置載入', required: true, icon: 'bi-gear', category: 'init' },
  { id: 'directories', label: '目錄建立', required: true, icon: 'bi-folder-check', category: 'init' },
  { id: 'cache_cleanup', label: '快取清理', required: false, icon: 'bi-trash', category: 'init' },
  { id: 'blueprints', label: 'API 路由', required: true, icon: 'bi-signpost-split', category: 'init' }
];

// Environment check items (runtime health)
const ENVIRONMENT_ITEMS = [
  { id: 'browser', label: '瀏覽器相容性', required: true, icon: 'bi-globe', category: 'env' },
  { id: 'flask', label: '後端服務', required: true, icon: 'bi-server', category: 'env' },
  { id: 'database', label: '資料庫連線', required: true, icon: 'bi-database', category: 'env' },
  { id: 'knowledge_base', label: '知識庫狀態', required: false, icon: 'bi-book', category: 'env' },
  { id: 'ai_service', label: 'AI 服務', required: false, icon: 'bi-robot', category: 'env' },
  { id: 'storage', label: '儲存目錄', required: true, icon: 'bi-folder', category: 'env' }
];

// Combined for backward compatibility
const CHECK_ITEMS = [...INITIALIZATION_ITEMS, ...ENVIRONMENT_ITEMS];

// Status icons mapping
const STATUS_ICONS = {
  pending: 'bi-circle text-secondary',
  loading: 'bi-arrow-repeat text-primary spin',
  success: 'bi-check-circle-fill text-success',
  warning: 'bi-exclamation-triangle-fill text-warning',
  error: 'bi-x-circle-fill text-danger'
};

// ==================== SystemChecker Class ====================

class SystemChecker {
  constructor(options = {}) {
    this.onComplete = options.onComplete || (() => {});
    this.onError = options.onError || ((errors) => console.error('System check errors:', errors));
    this.checkResults = {};
    this.startupStatus = null;  // Track startup API response
    this.modal = null;
    this.isChecking = false;
  }

  /**
   * Check if system check should run
   * @returns {boolean}
   */
  shouldRunCheck() {
    // Skip if already checked in this session
    if (sessionStorage.getItem(SYSTEM_CHECK_KEY) === 'passed') {
      return false;
    }
    return true;
  }

  /**
   * Mark system check as passed
   */
  markCheckPassed() {
    sessionStorage.setItem(SYSTEM_CHECK_KEY, 'passed');
  }

  /**
   * Run all system checks
   */
  async runAllChecks() {
    if (!this.shouldRunCheck()) {
      // Already checked, proceed directly
      this.onComplete();
      return;
    }

    this.isChecking = true;
    this.showModal();

    try {
      // Initialize UI with pending status
      this.renderCheckItems();

      // Phase 1: Check startup initialization status (backend startup)
      await this.checkStartupStatus();
      await this.delay(300);

      // Phase 2: Run browser check (client-side)
      await this.checkBrowser();
      await this.delay(200);

      // Phase 3: Check backend health API (runtime health)
      await this.checkBackendHealth();

      // Evaluate results and update UI
      this.evaluateResults();

    } catch (error) {
      console.error('System check failed:', error);
      this.handleCheckError(error);
    } finally {
      this.isChecking = false;
    }
  }

  /**
   * Show the system check modal
   */
  showModal() {
    const modalEl = document.getElementById('systemCheckModal');
    if (modalEl) {
      this.modal = new bootstrap.Modal(modalEl, {
        backdrop: 'static',
        keyboard: false
      });
      this.modal.show();
    }
  }

  /**
   * Hide the modal with fade animation
   */
  hideModal() {
    if (this.modal) {
      this.modal.hide();
    }
  }

  /**
   * Render check items in the modal with two sections
   */
  renderCheckItems() {
    const container = document.getElementById('systemCheckItems');
    if (!container) return;

    // Helper to render a single check item
    const renderItem = (item) => `
      <div class="system-check-item d-flex align-items-center py-2" id="check-${item.id}">
        <span class="check-icon me-3">
          <i class="bi ${STATUS_ICONS.pending}" id="icon-${item.id}"></i>
        </span>
        <span class="check-label flex-grow-1">
          <i class="bi ${item.icon} me-2 text-muted"></i>
          ${item.label}
          ${!item.required ? '<span class="badge bg-secondary ms-2" style="font-size: 0.65rem;">選用</span>' : ''}
        </span>
        <span class="check-status text-muted small" id="status-${item.id}">等待中</span>
      </div>
    `;

    // Initialization section
    const initHtml = `
      <div class="check-section mb-3">
        <h6 class="check-section-title text-muted mb-2">
          <i class="bi bi-rocket-takeoff me-2"></i>系統初始化
        </h6>
        <div class="check-items-group">
          ${INITIALIZATION_ITEMS.map(renderItem).join('')}
        </div>
      </div>
    `;

    // Environment check section
    const envHtml = `
      <div class="check-section">
        <h6 class="check-section-title text-muted mb-2">
          <i class="bi bi-shield-check me-2"></i>環境檢查
        </h6>
        <div class="check-items-group">
          ${ENVIRONMENT_ITEMS.map(renderItem).join('')}
        </div>
      </div>
    `;

    container.innerHTML = initHtml + envHtml;
  }

  /**
   * Update item status in UI
   * @param {string} id - Item ID
   * @param {string} status - Status (pending/loading/success/warning/error)
   * @param {string} message - Status message
   */
  updateItemStatus(id, status, message = '') {
    const iconEl = document.getElementById(`icon-${id}`);
    const statusEl = document.getElementById(`status-${id}`);
    const itemEl = document.getElementById(`check-${id}`);

    if (iconEl) {
      iconEl.className = `bi ${STATUS_ICONS[status]}`;
    }

    if (statusEl) {
      statusEl.textContent = message || this.getDefaultStatusMessage(status);
      statusEl.className = `check-status small ${this.getStatusClass(status)}`;
    }

    if (itemEl) {
      itemEl.className = `system-check-item d-flex align-items-center py-2 check-${status}`;
    }

    // Store result
    this.checkResults[id] = { status, message };
  }

  /**
   * Get default status message
   */
  getDefaultStatusMessage(status) {
    const messages = {
      pending: '等待中',
      loading: '檢查中...',
      success: '正常',
      warning: '警告',
      error: '失敗'
    };
    return messages[status] || '';
  }

  /**
   * Get status CSS class
   */
  getStatusClass(status) {
    const classes = {
      pending: 'text-muted',
      loading: 'text-primary',
      success: 'text-success',
      warning: 'text-warning',
      error: 'text-danger'
    };
    return classes[status] || 'text-muted';
  }

  /**
   * Check browser compatibility
   */
  async checkBrowser() {
    this.updateItemStatus('browser', 'loading', '檢查中...');

    // Simulate a small delay for visual feedback
    await this.delay(300);

    // Check for required browser features
    const checks = {
      fetch: typeof fetch !== 'undefined',
      promise: typeof Promise !== 'undefined',
      sessionStorage: typeof sessionStorage !== 'undefined',
      json: typeof JSON !== 'undefined'
    };

    const allPassed = Object.values(checks).every(v => v);

    if (allPassed) {
      this.updateItemStatus('browser', 'success', '相容');
    } else {
      const missing = Object.entries(checks)
        .filter(([k, v]) => !v)
        .map(([k]) => k);
      this.updateItemStatus('browser', 'error', `缺少: ${missing.join(', ')}`);
    }
  }

  /**
   * Check startup initialization status via /api/v2/startup/status
   */
  async checkStartupStatus() {
    // Mark all init items as loading
    INITIALIZATION_ITEMS.forEach(item => {
      this.updateItemStatus(item.id, 'loading', '檢查中...');
    });

    try {
      const response = await fetch(STARTUP_API_URL, {
        method: 'GET',
        headers: { 'Accept': 'application/json' },
        signal: AbortSignal.timeout(5000)  // 5 second timeout
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      this.processStartupStatus(data);

      // Store startup status for evaluateResults
      this.startupStatus = {
        canProceed: data.can_proceed,
        blockingIssues: data.blocking_issues || []
      };

    } catch (error) {
      console.error('[SystemChecker] Startup status check failed:', error);

      // If startup API fails, mark with warning (API may not be available yet)
      INITIALIZATION_ITEMS.forEach(item => {
        this.updateItemStatus(item.id, 'warning', '無法取得狀態');
      });

      this.startupStatus = { canProceed: true, blockingIssues: [] };
    }
  }

  /**
   * Process startup status response and update UI
   */
  processStartupStatus(data) {
    const components = data.components || {};

    // Config
    if (components.config) {
      const status = components.config.status === 'loaded' ? 'success' : 'error';
      this.updateItemStatus('config', status,
        components.config.status === 'loaded' ? '已載入' : '載入失敗');
    }

    // Directories
    if (components.directories) {
      const status = components.directories.status === 'ready' ? 'success' : 'error';
      const created = components.directories.created?.length || 0;
      const existing = components.directories.existing?.length || 0;
      this.updateItemStatus('directories', status,
        status === 'success' ? `${created + existing} 個目錄就緒` : '目錄建立失敗');
    }

    // Cache cleanup
    if (components.cache_cleanup) {
      const deleted = components.cache_cleanup.files_deleted || 0;
      this.updateItemStatus('cache_cleanup', 'success',
        deleted > 0 ? `已清理 ${deleted} 個檔案` : '無需清理');
    }

    // Blueprints
    if (components.blueprints) {
      const count = components.blueprints.list?.length || 0;
      this.updateItemStatus('blueprints',
        count >= 7 ? 'success' : 'warning',
        `${count} 個路由已註冊`);
    }
  }

  /**
   * Check backend health via API
   */
  async checkBackendHealth() {
    // Mark backend items as loading
    ['flask', 'database', 'knowledge_base', 'ai_service', 'storage'].forEach(id => {
      this.updateItemStatus(id, 'loading', '檢查中...');
    });

    try {
      const response = await fetch(HEALTH_API_URL, {
        method: 'GET',
        headers: { 'Accept': 'application/json' },
        signal: AbortSignal.timeout(10000) // 10 second timeout
      });

      const data = await response.json();

      // Update each component status
      if (data.checks) {
        this.processBackendChecks(data.checks);
      } else {
        // If response doesn't have checks, mark flask as healthy (API responded)
        this.updateItemStatus('flask', 'success', '運行中');
        ['database', 'knowledge_base', 'ai_service', 'storage'].forEach(id => {
          this.updateItemStatus(id, 'warning', '無法取得狀態');
        });
      }

    } catch (error) {
      console.error('Backend health check failed:', error);
      this.updateItemStatus('flask', 'error', '無法連線');
      ['database', 'knowledge_base', 'ai_service', 'storage'].forEach(id => {
        this.updateItemStatus(id, 'error', '後端無回應');
      });
    }
  }

  /**
   * Process backend check results
   */
  processBackendChecks(checks) {
    // Flask
    if (checks.flask) {
      this.updateItemStatus(
        'flask',
        checks.flask.status === 'healthy' ? 'success' : 'error',
        checks.flask.message || (checks.flask.status === 'healthy' ? '運行中' : '異常')
      );
    }

    // Database
    if (checks.database) {
      this.updateItemStatus(
        'database',
        checks.database.status === 'healthy' ? 'success' : 'error',
        checks.database.message || (checks.database.status === 'healthy' ? '連線正常' : '連線失敗')
      );
    }

    // Knowledge Base
    if (checks.knowledge_base) {
      const kbStatus = checks.knowledge_base.status;
      this.updateItemStatus(
        'knowledge_base',
        kbStatus === 'healthy' ? 'success' : (kbStatus === 'warning' ? 'warning' : 'error'),
        checks.knowledge_base.message || this.getDefaultStatusMessage(kbStatus)
      );
    }

    // AI Service
    if (checks.ai_service) {
      const aiStatus = checks.ai_service.status;
      let message = '';
      if (checks.ai_service.available && checks.ai_service.available.length > 0) {
        message = `${checks.ai_service.available.length} 個服務可用`;
      } else {
        message = checks.ai_service.message || '無可用服務';
      }
      this.updateItemStatus(
        'ai_service',
        aiStatus === 'healthy' ? 'success' : (aiStatus === 'warning' ? 'warning' : 'error'),
        message
      );
    }

    // Storage
    if (checks.storage) {
      this.updateItemStatus(
        'storage',
        checks.storage.status === 'healthy' ? 'success' : 'error',
        checks.storage.message || (checks.storage.status === 'healthy' ? '可寫入' : '無法寫入')
      );
    }
  }

  /**
   * Evaluate check results and show appropriate actions
   */
  evaluateResults() {
    const requiredItems = CHECK_ITEMS.filter(item => item.required);
    const nonRequiredItems = CHECK_ITEMS.filter(item => !item.required);

    // Check if all required items passed
    const allRequiredPassed = requiredItems.every(item => {
      const result = this.checkResults[item.id];
      return result && result.status === 'success';
    });

    // Check startup status (from /api/v2/startup/status)
    const startupCanProceed = this.startupStatus?.canProceed !== false;

    // Check for any non-required failures
    const hasNonRequiredFailure = nonRequiredItems.some(item => {
      const result = this.checkResults[item.id];
      return result && (result.status === 'error' || result.status === 'warning');
    });

    // Show action buttons
    const actionsEl = document.getElementById('systemCheckActions');
    const retryBtn = document.getElementById('systemCheckRetry');
    const skipBtn = document.getElementById('systemCheckSkip');
    const continueBtn = document.getElementById('systemCheckContinue');

    if (actionsEl) {
      actionsEl.style.display = 'flex';
    }

    // Combined success: all required passed AND startup can proceed
    const canContinue = allRequiredPassed && startupCanProceed;

    if (canContinue) {
      // All required checks passed
      if (hasNonRequiredFailure) {
        // Show warning but allow continue
        if (skipBtn) skipBtn.style.display = 'none';
        if (continueBtn) {
          continueBtn.style.display = 'inline-block';
          continueBtn.textContent = '繼續使用（部分功能可能受限）';
        }
      } else {
        // All checks passed
        this.markCheckPassed();
        // Auto-close after a short delay
        setTimeout(() => {
          this.hideModal();
          this.onComplete();
        }, 1000);
        return;
      }
    } else {
      // Required checks failed or startup cannot proceed
      if (retryBtn) retryBtn.style.display = 'inline-block';
      if (skipBtn) skipBtn.style.display = 'none';
      if (continueBtn) continueBtn.style.display = 'none';

      // Collect errors for callback
      const errors = requiredItems
        .filter(item => {
          const result = this.checkResults[item.id];
          return result && result.status !== 'success';
        })
        .map(item => ({
          id: item.id,
          label: item.label,
          ...this.checkResults[item.id]
        }));

      // Add startup blocking issues if any
      if (!startupCanProceed && this.startupStatus?.blockingIssues?.length > 0) {
        errors.push({
          id: 'startup',
          label: '系統初始化',
          status: 'error',
          message: this.startupStatus.blockingIssues.join(', ')
        });
      }

      this.onError(errors);
    }

    // Setup button handlers
    this.setupActionHandlers();
  }

  /**
   * Setup action button handlers
   */
  setupActionHandlers() {
    const retryBtn = document.getElementById('systemCheckRetry');
    const skipBtn = document.getElementById('systemCheckSkip');
    const continueBtn = document.getElementById('systemCheckContinue');

    if (retryBtn) {
      retryBtn.onclick = () => {
        this.checkResults = {};
        this.runAllChecks();
      };
    }

    if (skipBtn) {
      skipBtn.onclick = () => {
        this.markCheckPassed();
        this.hideModal();
        this.onComplete();
      };
    }

    if (continueBtn) {
      continueBtn.onclick = () => {
        this.markCheckPassed();
        this.hideModal();
        this.onComplete();
      };
    }
  }

  /**
   * Handle unexpected check error
   */
  handleCheckError(error) {
    // Show error in all items
    CHECK_ITEMS.forEach(item => {
      if (!this.checkResults[item.id] || this.checkResults[item.id].status === 'loading') {
        this.updateItemStatus(item.id, 'error', '檢查異常');
      }
    });

    // Show retry button
    const actionsEl = document.getElementById('systemCheckActions');
    const retryBtn = document.getElementById('systemCheckRetry');

    if (actionsEl) actionsEl.style.display = 'flex';
    if (retryBtn) retryBtn.style.display = 'inline-block';

    this.setupActionHandlers();
    this.onError([{ id: 'system', label: '系統', status: 'error', message: error.message }]);
  }

  /**
   * Utility: delay
   */
  delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }
}

// ==================== Auto-initialization ====================

// Make SystemChecker globally available
window.SystemChecker = SystemChecker;

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { SystemChecker, CHECK_ITEMS, SYSTEM_CHECK_KEY };
}
