// Popup interface logic for Ancient Indian Knowledge Overlay

const BACKEND_URL = "http://127.0.0.1:8001";

document.addEventListener("DOMContentLoaded", () => {
  const queryInput = document.getElementById("query-input");
  const categorySelect = document.getElementById("category-select");
  const searchBtn = document.getElementById("search-btn");
  const errorContainer = document.getElementById("error-container");
  const loadingContainer = document.getElementById("loading-container");
  const resultContainer = document.getElementById("result-container");
  const statusPill = document.getElementById("backend-status-pill");
  const statusText = document.getElementById("backend-status-text");

  const answerText = document.getElementById("answer-text");
  const groundingBadge = document.getElementById("grounding-badge");
  const categoryBadge = document.getElementById("category-badge");
  const relevanceScore = document.getElementById("relevance-score");
  const sourcesCount = document.getElementById("sources-count");
  const sourcesList = document.getElementById("sources-list");

  // Check backend health on load
  checkBackendHealth();

  // Quick topic chips
  document.querySelectorAll(".topic-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      queryInput.value = chip.dataset.topic;
      if (chip.dataset.cat) {
        categorySelect.value = chip.dataset.cat;
      }
      performSearch();
    });
  });

  // Enter key in textarea (without Shift) triggers search
  queryInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      performSearch();
    }
  });

  searchBtn.addEventListener("click", performSearch);

  function checkBackendHealth() {
    updateStatus("checking", "Checking");
    fetch(`${BACKEND_URL}/health`, { method: "GET" })
      .then((res) => {
        if (!res.ok) throw new Error("Health check failed");
        return res.json();
      })
      .then((data) => {
        updateStatus("online", "Online");
      })
      .catch((err) => {
        updateStatus("offline", "Offline");
      });
  }

  function updateStatus(state, label) {
    statusPill.className = `status-pill status-${state}`;
    statusText.textContent = label;
  }

  function showError(msg) {
    errorContainer.textContent = msg;
    errorContainer.style.display = "block";
    resultContainer.style.display = "none";
    loadingContainer.style.display = "none";
  }

  function hideError() {
    errorContainer.style.display = "none";
  }

  function performSearch() {
    const query = (queryInput.value || "").trim();
    if (!query) {
      showError("Please enter a question or topic to explore.");
      return;
    }

    hideError();
    loadingContainer.style.display = "flex";
    resultContainer.style.display = "none";
    searchBtn.disabled = true;

    const payload = {
      query: query,
      category: categorySelect.value || null,
      limit: 5,
    };

    fetch(`${BACKEND_URL}/query`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    })
      .then(async (res) => {
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(errData.detail || `Server error (${res.status})`);
        }
        return res.json();
      })
      .then((data) => {
        loadingContainer.style.display = "none";
        searchBtn.disabled = false;
        renderResults(data);
      })
      .catch((err) => {
        loadingContainer.style.display = "none";
        searchBtn.disabled = false;
        showError(
          `Connection error: ${err.message}. Please ensure the local FastAPI backend is running on 127.0.0.1:8001.`
        );
        updateStatus("offline", "Offline");
      });
  }

  function renderResults(data) {
    resultContainer.style.display = "flex";

    const isGrounded = data.grounded === true;
    groundingBadge.className = isGrounded
      ? "badge badge-grounded"
      : "badge badge-ungrounded";
    groundingBadge.textContent = isGrounded
      ? "✓ Grounded Evidence"
      : "✕ Insufficient Direct Evidence";

    if (data.category) {
      categoryBadge.style.display = "inline-block";
      categoryBadge.textContent = data.category.replace("_", " ");
    } else {
      categoryBadge.style.display = "none";
    }

    const confPct = Math.round((data.confidence || 0) * 100);
    relevanceScore.textContent = `Relevance: ${confPct}%`;

    answerText.textContent = data.answer;

    const sources = data.sources || [];
    sourcesCount.textContent = sources.length;

    if (sources.length === 0) {
      sourcesList.innerHTML = `<div style="color: #64748b; font-size: 11px;">No specific sources matched this query.</div>`;
    } else {
      sourcesList.innerHTML = sources
        .map(
          (s, i) => `
          <div class="source-item">
            <div class="source-title">[${s.citation_id || i + 1}] ${escapeHtml(s.title || "Academic Source")}</div>
            ${s.authors ? `<div class="source-authors">Authors: ${escapeHtml(s.authors.join(", "))}</div>` : ""}
            ${s.publication && s.publication.journal ? `<div class="source-authors">Publication: ${escapeHtml(s.publication.journal)} (${s.publication.year || ""})</div>` : ""}
            ${s.source_url ? `<a href="${s.source_url}" target="_blank" rel="noopener noreferrer" class="source-url">🔗 ${escapeHtml(s.source_url)}</a>` : ""}
          </div>
        `
        )
        .join("");
    }
  }

  function escapeHtml(str) {
    if (!str) return "";
    return str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }
});
