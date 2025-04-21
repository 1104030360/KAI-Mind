const API_BASE = '/api/v2';
const apiUrl = (path) => `${API_BASE}${path}`;
const SENTENCE_TAGS = ["high_risk", "escalate", "multi_user"];

window.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("sentenceForm");
  const textInput = document.getElementById("sentenceText");
  const tagInput = document.getElementById("sentenceTag");
  const listContainer = document.getElementById("existingSentences");
  const saveEditBtn = document.getElementById('saveEditBtn');
  const listWrapper = document.getElementById("existingListBody");
  const toggleBtn = document.getElementById("existingListToggle");
  const arrowIcon = document.getElementById("existingListArrow");

  const setListCollapsed = (collapsed) => {
    if (!listWrapper || !arrowIcon || !toggleBtn) return;
    listWrapper.classList.toggle("collapsed", collapsed);
    arrowIcon.classList.toggle("rotated", collapsed);
    toggleBtn.setAttribute("aria-expanded", String(!collapsed));
  };

  if (toggleBtn && listWrapper) {
    setListCollapsed(false);
    toggleBtn.addEventListener("click", () => {
      const next = !listWrapper.classList.contains("collapsed");
      setListCollapsed(next);
    });
  }

  // 側邊欄初始化
  const sidebarToggle = document.getElementById("sidebarToggle");
  const isCollapsed = localStorage.getItem("sidebarCollapsed") === "true";
  document.body.classList.toggle("sidebar-collapsed", isCollapsed);
  if (sidebarToggle) sidebarToggle.textContent = isCollapsed ? "→" : "←";
  if (sidebarToggle) sidebarToggle.onclick = () => {
    const collapsed = document.body.classList.toggle("sidebar-collapsed");
    localStorage.setItem("sidebarCollapsed", collapsed);
    sidebarToggle.textContent = collapsed ? "→" : "←";
  };
  if (!sidebarToggle) {
    document.body.classList.remove("sidebar-collapsed");
  }

  // 讀取語句資料
  const loadSentences = async () => {
    listContainer.innerHTML = `<p class="text-info"><i class="fas fa-sync fa-spin"></i> 正在載入語句資料...</p>`;
    try {
      const aggregated = [];
      for (const tag of SENTENCE_TAGS) {
        const res = await fetch(`${apiUrl('/sentence-db')}?category=${tag}`);
        if (!res.ok) {
          throw new Error(`fetch ${tag} failed`);
        }
        const data = await res.json();
        const sentences = Array.isArray(data.sentences) ? data.sentences : [];
        sentences.forEach(text => aggregated.push({ text, tag }));
      }
      localStorage.setItem("sentenceCache", JSON.stringify(aggregated));
      renderSentences(aggregated);
    } catch (err) {
      listContainer.innerHTML = `<p class="text-danger fw-bold"><i class="fas fa-times-circle"></i> 載入語句失敗</p>`;
      console.error(err);
    }
  };
  loadSentences();
  form.onsubmit = async e => {
    e.preventDefault();

    // 前端自動規則轉換
    let sentence = textInput.value.trim();

    // 1. 去掉包裹的引號
    if ((sentence.startsWith("'") && sentence.endsWith("'")) ||
      (sentence.startsWith('"') && sentence.endsWith('"'))) {
      sentence = sentence.slice(1, -1);
    }

    // 2. 去掉句尾逗號
    sentence = sentence.replace(/^[,，\s]+|[,，\s]+$/g, "");

    // 3. 轉成半形
    sentence = sentence.replace(/’/g, "'").replace(/“|”/g, '"').replace(/，/g, ",");

    // 4. 偵測多句（逗號/分號分隔），自動拆多筆存（進階功能，可以選擇不自動拆，直接 alert）
    // 範例：自動存多筆
    let sentences = sentence.split(/[,;，；]\s*/).map(s => s.trim()).filter(s => s.length > 0);

    // 若超過一句，提示使用者
    if (sentences.length > 1) {
      if (!confirm("偵測到你輸入了多個語句，將自動分成多筆儲存：\n" + sentences.join("\n"))) return;
    }

    for (let s of sentences) {
      if (!s) continue;
      const payload = {
        category: tagInput.value,
        sentence: s
      };
      const res = await fetch(apiUrl('/sentence-db'), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const result = await res.json().catch(() => ({}));
      if (!res.ok || result.status === 'error') {
        alert(result.message || "儲存失敗");
        return;
      }
    }
    await loadSentences();

    form.reset();
  };


  saveEditBtn.onclick = async () => {
    let editText = editNewText.value.trim();

    // 自動格式化
    if ((editText.startsWith("'") && editText.endsWith("'")) ||
      (editText.startsWith('"') && editText.endsWith('"'))) {
      editText = editText.slice(1, -1);
    }
    editText = editText.replace(/^[,，\s]+|[,，\s]+$/g, "");
    editText = editText.replace(/’/g, "'").replace(/“|”/g, '"').replace(/，/g, ",");

    // 不允許多句一起編輯
    if (editText.split(/[,;，；]\s*/).length > 1) {
      alert("請只編輯單一句語句，多句請分開新增！");
      return;
    }

    const payload = {
      tag: editTag.value,
      oldText: editOldText.value,
      newText: editText
    };
    const res = await fetch(apiUrl('/sentence-db'), {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        category: editTag.value,
        old_sentence: editOldText.value,
        new_sentence: editText
      })
    });
    const result = await res.json().catch(() => ({}));
    if (res.ok && result.status !== 'error') {
      await loadSentences();
      bootstrap.Modal.getOrCreateInstance(document.getElementById('editModal')).hide();
    } else {
      alert(result.message || "編輯失敗");
    }
  };










  // 語句渲染（不顯示 prompt）
  function renderSentences(data) {
    const grouped = {};
    data.forEach(item => {
      if (!grouped[item.tag]) grouped[item.tag] = [];
      grouped[item.tag].push(item);
    });

    listContainer.innerHTML = Object.entries(grouped).map(([tag, items]) => {
      const rows = items.map(e => {
        const encodedText = encodeURIComponent(e.text);

        return `
          <div class="sentence-card">
            <div class="sentence-content">
              <div class="sentence-text">${e.text}</div>
            </div>
            <div class="sentence-actions">
              <button class="btn-icon edit-btn" data-tag="${e.tag}" data-text="${encodedText}" title="編輯">
                <i class="fas fa-pencil-alt"></i>
              </button>
              <button class="btn-icon delete-btn" data-tag="${e.tag}" data-text="${encodedText}" title="刪除">
                <i class="fas fa-trash-alt"></i>
              </button>
            </div>
          </div>
        `;
      }).join("");

      return `
        <div class="col-12">
          <div class="category-section">
            <details class="category-accordion" open>
              <summary>
                <span class="category-title">${tagToText(tag)} <span class="badge rounded-pill bg-light text-dark ms-2">${items.length}</span></span>
              </summary>
              <div class="sentence-list">
                ${rows}
              </div>
            </details>
          </div>
        </div>
      `;
    }).join("");

    // 綁定編輯按鈕
    document.querySelectorAll('.edit-btn').forEach(btn => {
      btn.onclick = () => {
        document.getElementById('editTag').value = btn.dataset.tag;
        document.getElementById('editOldText').value = decodeURIComponent(btn.dataset.text);
        document.getElementById('editNewText').value = decodeURIComponent(btn.dataset.text);
        bootstrap.Modal.getOrCreateInstance(document.getElementById('editModal')).show();
      };
    });

    // 刪除按鈕
    document.querySelectorAll('.delete-btn').forEach(btn => {
      btn.onclick = async () => {
        const tag = btn.dataset.tag;
        const text = decodeURIComponent(btn.dataset.text);
        if (!confirm(`確定要刪除這句語句嗎？\n「${text}」`)) return;

        const res = await fetch(apiUrl('/sentence-db'), {
          method: "DELETE",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ category: tag, sentence: text })
        });
        const result = await res.json().catch(() => ({}));
        if (res.ok && result.status !== 'error') {
          await loadSentences();
        } else {
          alert(result.message || "刪除失敗");
        }
      };
    });
  }

  // 標籤顯示
  function tagToText(tag) {
    const style = "style=\"color:#1f2a37;font-weight:600\"";
    switch (tag) {
      case "high_risk": return `<span ${style}><i class="fas fa-exclamation-triangle text-warning"></i> 高風險</span>`;
      case "escalate": return `<span ${style}><i class="fas fa-chart-line text-danger"></i> 升級處理</span>`;
      case "multi_user": return `<span ${style}><i class="fas fa-users text-info"></i> 多人影響</span>`;
      default: return `<span ${style}><i class="fas fa-folder text-secondary"></i> 未分類</span>`;
    }
  }
});

// 頁面導覽
function navigateTo1(page) {
  const paths = {
    upload: "/",
    result: "/result",
    history: "/history",
    cluster: "/generate_cluster",
    manual: "/manual_input",
    gpt_prompt: "/system_settings",  // Redirected to unified settings page
    chat: "/chat"
  };
  window.location.href = paths[page] || "/";
}
