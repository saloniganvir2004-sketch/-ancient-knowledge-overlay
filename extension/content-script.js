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



  // Receive and display automatic contextual recommendations
  chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action !== "AIKO_CONTEXT_RECOMMENDATIONS") return false;
    console.log("[AIKO] Recommendation message received:", request.data);

    const data = request.data || {};
    const matches = data.matches || data.results || [];

    if (!matches.length) {
      console.warn("[AIKO] Received empty recommendations.");
      sendResponse({ success: true, count: 0 });
      return false;
    }

    let panel = document.getElementById("aiko-context-recommendations");

    if (!panel) {
      panel = document.createElement("section");
      panel.id = "aiko-context-recommendations";
      panel.style.cssText = [
        "position:fixed",
        "right:18px",
        "bottom:18px",
        "width:340px",
        "max-height:55vh",
        "overflow:auto",
        "z-index:2147483646",
        "background:#ffffff",
        "color:#172033",
        "border:1px solid #dbe3ee",
        "border-radius:12px",
        "padding:16px",
        "box-shadow:0 8px 30px rgba(0,0,0,.18)",
        "font:13px/1.5 system-ui,sans-serif"
      ].join(";");

      document.body.appendChild(panel);
      console.log("[AIKO] Recommendation panel created.");
    }

    panel.replaceChildren();

    const heading = document.createElement("strong");
    heading.textContent = "Ancient Knowledge · Related to this page";
    panel.appendChild(heading);

    const close = document.createElement("button");
    close.textContent = "×";
    close.setAttribute("aria-label", "Close recommendations");
    close.style.cssText = "float:right;border:0;background:none;font-size:20px;cursor:pointer";
    close.addEventListener("click", () => panel.remove());
    panel.appendChild(close);

    matches.slice(0, 5).forEach((item) => {
      const card = document.createElement("div");
      card.style.cssText = "padding:10px 0;border-bottom:1px solid #e5eaf0";

      const title = document.createElement("div");
      title.style.fontWeight = "600";
      title.textContent = item.title || item.document_id || item.chunk_id || "Knowledge match";

      const content = document.createElement("p");
      content.style.cssText = "margin:5px 0;color:#475569";
      content.textContent = (item.content || item.text || item.snippet || "").slice(0, 240);

      card.append(title, content);
      panel.appendChild(card);
    });

    sendResponse({ success: true, count: matches.length });
    return false;
  });

  // Automatic visible-page context analysis
  let aikoAnalysisTimer = null;
  let aikoLastContext = "";

  function extractVisiblePageContext() {
    const visible = (el) => {
      const rect = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      return rect.width > 0 && rect.height > 0 &&
        rect.bottom > 0 && rect.top < window.innerHeight &&
        style.display !== "none" &&
        style.visibility !== "hidden" &&
        style.opacity !== "0";
    };

    const elements = document.querySelectorAll(
      "h1,h2,h3,p,li,td,th,article,main,[role='main']"
    );

    const text = [...elements]
      .filter(visible)
      .map(el => (el.innerText || "").trim())
      .filter(Boolean)
      .join(" ")
      .replace(/\s+/g, " ")
      .slice(0, 6000);

    return {
      title: document.title,
      url: location.href,
      text
    };
  }

  function scheduleAikoContextAnalysis() {
    clearTimeout(aikoAnalysisTimer);

    aikoAnalysisTimer = setTimeout(() => {
      const context = extractVisiblePageContext();

      if (context.text.length < 150) return;

      const fingerprint = context.title + "|" + context.text.slice(0, 1200);
      if (fingerprint === aikoLastContext) return;

      aikoLastContext = fingerprint;

      chrome.runtime.sendMessage({
        action: "AIKO_ANALYSE_CONTEXT",
        context
      });
    }, 1200);
  }

  window.addEventListener("load", scheduleAikoContextAnalysis);
  window.addEventListener("scroll", scheduleAikoContextAnalysis, {
    passive: true
  });
  document.addEventListener("DOMContentLoaded", scheduleAikoContextAnalysis);

  const aikoContextObserver = new MutationObserver(() => {
    scheduleAikoContextAnalysis();
  });

  aikoContextObserver.observe(document.documentElement, {
    childList: true,
    subtree: true,
    characterData: true
  });

  scheduleAikoContextAnalysis();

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
