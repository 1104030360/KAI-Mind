/**
 * KAI Mind - Status Page Logic
 * System health check and status display
 *
 * Fetches data from:
 * - /api/v2/startup/status (initialization status)
 * - /api/v2/health (environment health checks)
 */

// ==================== Configuration ====================

const STATUS_CONFIG = {
    // Required checks - system cannot proceed if these fail
    requiredChecks: {
        initialization: ['config', 'directories', 'blueprints'],
        environment: ['flask', 'database', 'storage']
    },

    // Check mapping from API response to UI elements
    initMapping: {
        'config': { key: 'config', name: '設定檔載入' },
        'directories': { key: 'directories', name: '目錄建立' },
        'cache_cleanup': { key: 'cache_cleanup', name: '快取清理' },
        'blueprints': { key: 'blueprints', name: 'API 路由註冊' }
    },

    envMapping: {
        'flask': { key: 'flask', name: 'Flask 服務' },
        'database': { key: 'database', name: '資料庫連線' },
        'knowledge_base': { key: 'knowledge_base', name: '知識庫' },
        'ai_service': { key: 'ai_service', name: 'AI 服務' },
        'storage': { key: 'storage', name: '儲存空間' }
    },

    // Timing
    checkDelay: 200, // Delay between visual updates (ms)
    redirectDelay: 1500 // Delay before auto-redirect on success (ms)
};

// ==================== State ====================

let checkResults = {
    initialization: {},
    environment: {}
};

let hasRequiredFailure = false;
let hasWarnings = false;

// ==================== DOM Elements ====================

const elements = {
    initItems: document.getElementById('initItems'),
    envItems: document.getElementById('envItems'),
    summarySection: document.getElementById('summarySection'),
    summaryMessage: document.getElementById('summaryMessage'),
    actionSection: document.getElementById('actionSection')
};

// ==================== Status Icons ====================

const STATUS_ICONS = {
    pending: '<i class="fa-solid fa-circle-notch fa-spin"></i>',
    success: '<i class="fa-solid fa-check"></i>',
    warning: '<i class="fa-solid fa-exclamation"></i>',
    error: '<i class="fa-solid fa-xmark"></i>'
};

// ==================== Main Execution ====================

document.addEventListener('DOMContentLoaded', async function() {
    console.log('[StatusPage] Starting system health checks...');

    try {
        // Phase 1: Check initialization status
        await checkInitializationStatus();

        // Small delay for visual effect
        await delay(STATUS_CONFIG.checkDelay);

        // Phase 2: Check environment health
        await checkEnvironmentHealth();

        // Phase 3: Evaluate results and show actions
        evaluateResults();

    } catch (error) {
        console.error('[StatusPage] Critical error:', error);
        showCriticalError(error.message);
    }
});

// ==================== API Calls ====================

/**
 * Fetch and display initialization status
 */
async function checkInitializationStatus() {
    console.log('[StatusPage] Checking initialization status...');

    try {
        const response = await fetch('/api/v2/startup/status', {
            method: 'GET',
            headers: { 'Accept': 'application/json' }
        });

        if (!response.ok) {
            throw new Error(`Startup status check failed: ${response.status}`);
        }

        const data = await response.json();
        console.log('[StatusPage] Startup status:', data);

        // Process each initialization component
        const components = data.components || {};

        // Config
        await updateCheckItem('config', evaluateComponentStatus(components.config, 'loaded'));

        // Directories
        await updateCheckItem('directories', evaluateComponentStatus(components.directories, 'ready'));

        // Cache cleanup (optional)
        await updateCheckItem('cache_cleanup', evaluateComponentStatus(components.cache_cleanup, 'completed', true));

        // Blueprints
        await updateCheckItem('blueprints', evaluateComponentStatus(components.blueprints, 'registered'));

    } catch (error) {
        console.error('[StatusPage] Initialization check error:', error);

        // Mark all init checks as error
        for (const key of Object.keys(STATUS_CONFIG.initMapping)) {
            await updateCheckItem(key, 'error');
        }
    }
}

/**
 * Fetch and display environment health
 */
async function checkEnvironmentHealth() {
    console.log('[StatusPage] Checking environment health...');

    try {
        const response = await fetch('/api/v2/health', {
            method: 'GET',
            headers: { 'Accept': 'application/json' }
        });

        if (!response.ok) {
            throw new Error(`Health check failed: ${response.status}`);
        }

        const data = await response.json();
        console.log('[StatusPage] Health status:', data);

        const checks = data.checks || {};

        // Flask
        await updateCheckItem('flask', mapHealthStatus(checks.flask));

        // Database
        await updateCheckItem('database', mapHealthStatus(checks.database));

        // Knowledge Base (optional)
        await updateCheckItem('knowledge_base', mapHealthStatus(checks.knowledge_base, true));

        // AI Service (optional)
        await updateCheckItem('ai_service', mapHealthStatus(checks.ai_service, true));

        // Storage
        await updateCheckItem('storage', mapHealthStatus(checks.storage));

    } catch (error) {
        console.error('[StatusPage] Environment check error:', error);

        // Mark all env checks as error
        for (const key of Object.keys(STATUS_CONFIG.envMapping)) {
            await updateCheckItem(key, 'error');
        }
    }
}

// ==================== Status Evaluation ====================

/**
 * Evaluate component status from startup API
 */
function evaluateComponentStatus(component, expectedStatus, isOptional = false) {
    if (!component) {
        return isOptional ? 'warning' : 'error';
    }

    const status = component.status?.toLowerCase() || '';

    if (status === expectedStatus || status === 'ready' || status === 'loaded' ||
        status === 'completed' || status === 'registered' || status === 'not_needed') {
        return 'success';
    }

    if (status === 'warning' || status === 'skipped') {
        return 'warning';
    }

    return isOptional ? 'warning' : 'error';
}

/**
 * Map health API status to UI status
 */
function mapHealthStatus(check, isOptional = false) {
    if (!check) {
        return isOptional ? 'warning' : 'error';
    }

    const status = check.status?.toLowerCase() || '';

    if (status === 'healthy') {
        return 'success';
    }

    if (status === 'warning' || status === 'degraded') {
        return 'warning';
    }

    return isOptional ? 'warning' : 'error';
}

// ==================== UI Updates ====================

/**
 * Update a check item's visual status
 */
async function updateCheckItem(checkKey, status) {
    const item = document.querySelector(`.check-item[data-check="${checkKey}"]`);
    if (!item) {
        console.warn(`[StatusPage] Check item not found: ${checkKey}`);
        return;
    }

    const statusEl = item.querySelector('.check-status');
    if (!statusEl) return;

    // Store result
    const isInitCheck = STATUS_CONFIG.initMapping[checkKey] !== undefined;
    if (isInitCheck) {
        checkResults.initialization[checkKey] = status;
    } else {
        checkResults.environment[checkKey] = status;
    }

    // Add delay for sequential visual effect
    await delay(STATUS_CONFIG.checkDelay);

    // Update UI
    statusEl.className = `check-status ${status}`;
    statusEl.innerHTML = STATUS_ICONS[status] || STATUS_ICONS.pending;

    console.log(`[StatusPage] ${checkKey}: ${status}`);
}

/**
 * Evaluate all results and update summary/actions
 */
function evaluateResults() {
    console.log('[StatusPage] Evaluating results...');
    console.log('[StatusPage] Init results:', checkResults.initialization);
    console.log('[StatusPage] Env results:', checkResults.environment);

    // Check for required failures
    hasRequiredFailure = false;
    hasWarnings = false;

    // Check initialization required items
    for (const key of STATUS_CONFIG.requiredChecks.initialization) {
        const status = checkResults.initialization[key];
        if (status === 'error') {
            hasRequiredFailure = true;
        } else if (status === 'warning') {
            hasWarnings = true;
        }
    }

    // Check environment required items
    for (const key of STATUS_CONFIG.requiredChecks.environment) {
        const status = checkResults.environment[key];
        if (status === 'error') {
            hasRequiredFailure = true;
        } else if (status === 'warning') {
            hasWarnings = true;
        }
    }

    // Check optional items for warnings
    for (const key of Object.keys(checkResults.initialization)) {
        if (!STATUS_CONFIG.requiredChecks.initialization.includes(key)) {
            if (checkResults.initialization[key] === 'warning' || checkResults.initialization[key] === 'error') {
                hasWarnings = true;
            }
        }
    }

    for (const key of Object.keys(checkResults.environment)) {
        if (!STATUS_CONFIG.requiredChecks.environment.includes(key)) {
            if (checkResults.environment[key] === 'warning' || checkResults.environment[key] === 'error') {
                hasWarnings = true;
            }
        }
    }

    // Update UI based on results
    if (hasRequiredFailure) {
        showErrorState();
    } else if (hasWarnings) {
        showWarningState();
    } else {
        showSuccessState();
    }
}

/**
 * Show success state - all checks passed
 */
function showSuccessState() {
    console.log('[StatusPage] All checks passed!');

    elements.summaryMessage.className = 'summary-message success';
    elements.summaryMessage.innerHTML = `
        <i class="fa-solid fa-circle-check"></i>
        <span>所有系統檢查通過</span>
    `;

    elements.actionSection.innerHTML = `
        <a href="/main" class="primary-button">
            <span>進入系統</span>
            <i class="fa-solid fa-arrow-right"></i>
        </a>
    `;

    // Auto-redirect after delay
    setTimeout(() => {
        window.location.href = '/main';
    }, STATUS_CONFIG.redirectDelay);
}

/**
 * Show warning state - optional checks have issues
 */
function showWarningState() {
    console.log('[StatusPage] Warnings detected (optional components)');

    elements.summaryMessage.className = 'summary-message warning';
    elements.summaryMessage.innerHTML = `
        <i class="fa-solid fa-triangle-exclamation"></i>
        <span>部分非必要服務未就緒</span>
    `;

    elements.actionSection.innerHTML = `
        <a href="/main" class="primary-button">
            <span>進入系統</span>
            <i class="fa-solid fa-arrow-right"></i>
        </a>
        <p class="warning-text">選用服務（知識庫、AI 服務）可能無法使用</p>
    `;
}

/**
 * Show error state - required checks failed
 */
function showErrorState() {
    console.log('[StatusPage] Required checks failed!');

    elements.summaryMessage.className = 'summary-message error';
    elements.summaryMessage.innerHTML = `
        <i class="fa-solid fa-circle-xmark"></i>
        <span>必要系統檢查未通過</span>
    `;

    elements.actionSection.innerHTML = `
        <button class="primary-button" onclick="retryChecks()">
            <i class="fa-solid fa-rotate-right"></i>
            <span>重新檢查</span>
        </button>
        <button class="secondary-button" onclick="forceEnter()">
            強制進入系統
        </button>
    `;
}

/**
 * Show critical error - API completely failed
 */
function showCriticalError(message) {
    elements.summaryMessage.className = 'summary-message error';
    elements.summaryMessage.innerHTML = `
        <i class="fa-solid fa-circle-xmark"></i>
        <span>系統檢查發生錯誤</span>
    `;

    elements.actionSection.innerHTML = `
        <button class="primary-button" onclick="retryChecks()">
            <i class="fa-solid fa-rotate-right"></i>
            <span>重新檢查</span>
        </button>
        <p class="warning-text">${message}</p>
    `;
}

// ==================== Actions ====================

/**
 * Retry all checks
 */
function retryChecks() {
    console.log('[StatusPage] Retrying checks...');

    // Reset state
    checkResults = { initialization: {}, environment: {} };
    hasRequiredFailure = false;
    hasWarnings = false;

    // Reset UI
    document.querySelectorAll('.check-status').forEach(el => {
        el.className = 'check-status pending';
        el.innerHTML = STATUS_ICONS.pending;
    });

    elements.summaryMessage.className = 'summary-message checking';
    elements.summaryMessage.innerHTML = `
        <i class="fa-solid fa-circle-notch fa-spin"></i>
        <span>正在重新檢查系統狀態...</span>
    `;

    elements.actionSection.innerHTML = '';

    // Re-run checks
    setTimeout(async () => {
        await checkInitializationStatus();
        await delay(STATUS_CONFIG.checkDelay);
        await checkEnvironmentHealth();
        evaluateResults();
    }, 500);
}

/**
 * Force enter system despite failures
 */
function forceEnter() {
    console.log('[StatusPage] Force entering system...');
    window.location.href = '/main';
}

// ==================== Utilities ====================

/**
 * Promise-based delay
 */
function delay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}
