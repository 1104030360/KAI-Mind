// static/js/config.js
// Weight Configuration Validation

/**
 * Validate weight sum
 * @returns {boolean} Whether the sum is valid
 */
function validateWeightSum() {
    const severityWeightEl = document.getElementById('severity-weight');
    const frequencyWeightEl = document.getElementById('frequency-weight');
    const warningEl = document.getElementById('weight-warning');
    const saveBtn = document.getElementById('save-weight-btn');

    if (!severityWeightEl || !frequencyWeightEl || !warningEl || !saveBtn) {
        return false;
    }

    const severityWeight = parseFloat(severityWeightEl.value) || 0;
    const frequencyWeight = parseFloat(frequencyWeightEl.value) || 0;
    const sum = severityWeight + frequencyWeight;

    const tolerance = 0.0001;  // Tolerance for floating point comparison
    const isValid = Math.abs(sum - 1.0) < tolerance;

    // Update UI
    if (!isValid) {
        warningEl.textContent = `⚠️ 權重總和 ${sum.toFixed(4)} ≠ 1.0，請調整`;
        warningEl.className = 'alert alert-warning';
        warningEl.style.display = 'block';
        saveBtn.disabled = true;
    } else {
        warningEl.innerHTML = `<i class="bi bi-check-circle-fill me-2"></i>權重總和 = 1.0 ✓`;
        warningEl.className = 'alert alert-success';
        warningEl.style.display = 'block';
        saveBtn.disabled = false;
    }

    return isValid;
}

/**
 * Save weight configuration
 */
async function saveWeightConfig() {
    const severityWeight = parseFloat(document.getElementById('severity-weight').value);
    const frequencyWeight = parseFloat(document.getElementById('frequency-weight').value);

    // Validate again before saving
    if (!validateWeightSum()) {
        alert("權重總和不等於 1.0，無法儲存");
        return;
    }

    try {
        const response = await fetch('/api/config/weight', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                severity_weight: severityWeight,
                frequency_weight: frequencyWeight
            })
        });

        const result = await response.json();

        if (response.ok && (result.status === 'success' || result.success)) {
            alert("權重配置已儲存");
        } else {
            alert("儲存失敗：" + (result.message || result.error || "未知錯誤"));
        }
    } catch (err) {
        alert("發送錯誤：" + err.message);
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    const severityInput = document.getElementById('severity-weight');
    const frequencyInput = document.getElementById('frequency-weight');
    const saveBtn = document.getElementById('save-weight-btn');

    if (severityInput && frequencyInput && saveBtn) {
        // Bind input events
        severityInput.addEventListener('input', validateWeightSum);
        frequencyInput.addEventListener('input', validateWeightSum);

        // Bind save button
        saveBtn.addEventListener('click', saveWeightConfig);

        // Validate once on page load
        validateWeightSum();
    }
});
