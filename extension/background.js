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
    const endpoint = request.endpoint || "/query";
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

  if (request.action === "AIKO_CHECK_HEALTH") {
    fetch(`${BACKEND_URL}/health`, { method: "GET" })
      .then((res) => res.json())
      .then((data) => sendResponse({ success: true, data }))
      .catch((err) => sendResponse({ success: false, error: err.message }));
    return true;
  }
});
