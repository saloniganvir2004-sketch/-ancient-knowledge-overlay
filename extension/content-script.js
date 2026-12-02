// Content script for Ancient Indian Knowledge Overlay

(function () {
  let triggerBtn = null;
  let overlayModal = null;
  let currentSelectionText = "";

  // Remove existing trigger button if any
  function removeTriggerBtn() {
    if (triggerBtn && triggerBtn.parentNode) {
      triggerBtn.parentNode.removeChild(triggerBtn);
    }
    triggerBtn = null;
  }

  // Remove modal if any
  function removeOverlayModal() {
    if (overlayModal && overlayModal.parentNode) {
      overlayModal.parentNode.removeChild(overlayModal);
    }
    overlayModal = null;
  }

  // Listen for text selection
  document.addEventListener("mouseup", (e) => {
    // If click happened inside modal or trigger button, ignore
    if (overlayModal && overlayModal.contains(e.target)) return;
    if (triggerBtn && triggerBtn.contains(e.target)) return;

    setTimeout(() => {
      const selection = window.getSelection();
      const text = (selection ? selection.toString() : "").trim();

      if (text.length >= 3 && text.length <= 500) {
        currentSelectionText = text;
        showTriggerButton(e.pageX, e.pageY);
      } else {
        removeTriggerBtn();
      }
    }, 10);
  });

  // Hide button on mousedown outside
  document.addEventListener("mousedown", (e) => {
    if (triggerBtn && !triggerBtn.contains(e.target)) {
      removeTriggerBtn();
    }
  });

  // Close modal on Escape
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      removeOverlayModal();
      removeTriggerBtn();
    }
  });

  // Listen for background worker messages (e.g., context menu lookup)
  chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === "AIKO_LOOKUP_TEXT") {
      removeTriggerBtn();
      openKnowledgeOverlay(request.text);
    }
  });

  // Show unobtrusive trigger button near selected text
  function showTriggerButton(x, y) {
    removeTriggerBtn();

    triggerBtn = document.createElement("div");
    triggerBtn.id = "aiko-trigger-btn";
    triggerBtn.innerHTML = `<span>✦</span> Explain Knowledge`;
    triggerBtn.style.left = `${Math.min(window.innerWidth - 160 + window.scrollX, x + 8)}px`;
    triggerBtn.style.top = `${y + 12}px`;

    triggerBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const textToQuery = currentSelectionText;
      removeTriggerBtn();
      openKnowledgeOverlay(textToQuery);
    });

    document.body.appendChild(triggerBtn);
  }

  // Open the research knowledge overlay card
  function openKnowledgeOverlay(queryText) {
    removeOverlayModal();

    overlayModal = document.createElement("div");
    overlayModal.id = "aiko-overlay-modal";

    overlayModal.innerHTML = `
      <div class="aiko-header">
        <div class="aiko-header-title">
          <span>🏛</span> Ancient Knowledge Overlay
        </div>
        <button class="aiko-close-btn" id="aiko-modal-close" title="Close (Esc)">✕</button>
      </div>
      <div class="aiko-body">
        <div class="aiko-query-box">Selected: "${escapeHtml(queryText)}"</div>
        <div id="aiko-modal-content">
          <div class="aiko-loading">
            <div class="aiko-spinner"></div>
            <div>Querying local knowledge base...</div>
          </div>
        </div>
      </div>
    `;

    document.body.appendChild(overlayModal);

    document.getElementById("aiko-modal-close").addEventListener("click", () => {
      removeOverlayModal();
    });

    // Query backend via background worker
    chrome.runtime.sendMessage(
      {
        action: "AIKO_QUERY_BACKEND",
        endpoint: "/query",
        payload: {
          query: queryText,
          limit: 4
        }
      },
      (response) => {
        const contentEl = document.getElementById("aiko-modal-content");
        if (!contentEl) return;

        if (!response || !response.success) {
          contentEl.innerHTML = `
            <div class="aiko-error-box">
              <strong>Backend Offline or Error:</strong><br>
              ${escapeHtml(response ? response.error : "Could not reach local backend at http://127.0.0.1:8001. Ensure the FastAPI server is running.")}
            </div>
          `;
          return;
        }

        const data = response.data;
        renderOverlayResult(contentEl, data);
      }
    );
  }

  function renderOverlayResult(container, data) {
    const isGrounded = data.grounded === true;
    const confidencePct = Math.round((data.confidence || 0) * 100);

    let statusBadge = isGrounded
      ? `<span class="aiko-status-badge aiko-status-grounded">✓ Grounded (${confidencePct}% Relevance)</span>`
      : `<span class="aiko-status-badge aiko-status-ungrounded">✕ Insufficient Direct Evidence</span>`;

    let sourcesHtml = "";
    if (data.sources && data.sources.length > 0) {
      sourcesHtml = `
        <div class="aiko-sources-section">
          <div class="aiko-sources-header">Verified Sources & Citations (${data.sources.length})</div>
          ${data.sources
            .map(
              (s, i) => `
            <div class="aiko-source-item">
              <div class="aiko-source-title">[${s.citation_id || i + 1}] ${escapeHtml(s.title || "Academic Source")}</div>
              ${s.authors ? `<div style="color: #64748b; font-size: 11px;">Authors: ${escapeHtml(s.authors.join(", "))}</div>` : ""}
              ${s.source_url ? `<a href="${s.source_url}" target="_blank" rel="noopener noreferrer" class="aiko-source-link">🔗 ${escapeHtml(s.source_url)}</a>` : ""}
            </div>
          `
            )
            .join("")}
        </div>
      `;
    }

    container.innerHTML = `
      <div>${statusBadge}</div>
      <div class="aiko-answer">${escapeHtml(data.answer)}</div>
      ${sourcesHtml}
    `;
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
})();
