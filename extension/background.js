// Background Service Worker for Ancient Indian Knowledge Overlay

const BACKEND_URL = "http://127.0.0.1:8001";

// Register context menu on text selection
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "aiko-lookup-selection",
    title: "Explain with Ancient Knowledge Overlay",
    contexts: ["selection"]
  });
});

// Handle context menu clicks
chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === "aiko-lookup-selection" && tab && tab.id) {
    const selectedText = (info.selectionText || "").trim();
    if (selectedText) {
      chrome.tabs.sendMessage(tab.id, {
        action: "AIKO_LOOKUP_TEXT",
        text: selectedText
      }).catch((err) => {
        console.warn("Could not send message to active tab:", err);
      });
    }
  }
});

// Centralized message broker between popup/content script and local backend
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "AIKO_QUERY_BACKEND") {
    const allowedEndpoints = new Set([
      "/query",
      "/chat",
      "/match-topic"
    ]);

    const endpoint = request.endpoint || "/query";

    if (!allowedEndpoints.has(endpoint)) {
      sendResponse({
        success: false,
        error: "Endpoint not permitted."
      });
      return false;
    }

    const payload = request.payload || {};

    fetch(`${BACKEND_URL}${endpoint}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    })
      .then(async (response) => {
        if (!response.ok) {
          const errData = await response.json().catch(() => ({}));
          throw new Error(errData.detail || `Server error (${response.status})`);
        }
        return response.json();
      })
      .then((data) => {
        sendResponse({ success: true, data });
      })
      .catch((error) => {
        sendResponse({
          success: false,
          error: error.message || "Failed to connect to local backend at 127.0.0.1:8001"
        });
      });

    return true; // Keep message channel open for async response
  }

  if (request.action === "AIKO_ANALYSE_CONTEXT") {
    const context = request.context || {};
    const pageTitle = (context.title || "").trim();
    const searchTopic = pageTitle
      .replace(/\s*[-|–]\s*Google Search.*$/i, "")
      .replace(/\s*[-|–]\s*Bing.*$/i, "")
      .replace(/\s*[-|–]\s*Yahoo.*$/i, "")
      .trim();

    const text = (searchTopic || pageTitle || context.text || "")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 950);

    if (text.length < 3) {
      sendResponse({ success: false, error: "Insufficient visible content." });
      return false;
    }

    fetch(`${BACKEND_URL}/match-topic`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic: text,
        limit: 5
      })
    })
      .then(async response => {
        if (!response.ok) {
          const data = await response.json().catch(() => ({}));
          throw new Error(data.detail || `Server error (${response.status})`);
        }
        return response.json();
      })
      .then(data => {
        if (!sender.tab?.id) {
          sendResponse({ success: false, error: "No originating browser tab." });
          return;
        }

        chrome.tabs.sendMessage(
          sender.tab.id,
          {
            action: "AIKO_CONTEXT_RECOMMENDATIONS",
            data
          },
          () => {
            const error = chrome.runtime.lastError;
            if (error) {
              console.error("AIKO recommendation delivery failed:", error.message);
              sendResponse({ success: false, error: error.message });
              return;
            }

            console.log("AIKO recommendations delivered:", data.count);
            sendResponse({ success: true });
          }
        );
      })
      .catch(error => {
        sendResponse({ success: false, error: error.message });
      });

    return true;
  }

  if (request.action === "AIKO_CHECK_HEALTH") {
    fetch(`${BACKEND_URL}/health`, { method: "GET" })
      .then((res) => res.json())
      .then((data) => sendResponse({ success: true, data }))
      .catch((err) => sendResponse({ success: false, error: err.message }));
    return true;
  }
});
