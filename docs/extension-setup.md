# Chrome Browser Extension Setup Guide

## Overview

The Ancient Indian Knowledge Overlay browser extension is developed using Chrome Manifest V3. It connects directly to the local FastAPI backend at `http://127.0.0.1:8000`.

## Installation Steps (Developer Mode)

1. Open Google Chrome, Chromium, or Brave.
2. In the address bar, navigate to:
   ```
   chrome://extensions
   ```
3. Enable **Developer mode** using the toggle in the top-right corner.
4. Click **Load unpacked** in the top-left corner.
5. Select the `extension/` folder inside this repository:
   ```
   ancient-knowledge-extension/extension/
   ```
6. The extension card **"Ancient Indian Knowledge Overlay"** will now appear in your extensions list.
7. Click the extension puzzle icon in the Chrome toolbar and pin **Ancient Knowledge Overlay** for quick access.

## Features & Usage

### 1. In-Page Contextual Knowledge Overlay
* Visit any webpage (e.g., Wikipedia or an article discussing history, science, or philosophy).
* Select/highlight text mentioning ancient Indian scholars, texts, or technologies (e.g., "Aryabhata", "Charaka Samhita", "Delhi Iron Pillar", "Sulba Sutras", "Arthashastra").
* A floating button titled **"✦ Explain Knowledge"** will appear near your selection.
* Click the button (or right-click the selected text and choose **"Explain with Ancient Knowledge Overlay"**).
* An in-page modal appears with:
  * Selected query preview.
  * Grounding status badge (e.g., "✓ Grounded (67% Relevance)").
  * Synthesized answer with numbered citations `[1]`, `[2]`.
  * Verified academic sources with direct URLs.
* Press `Esc` or click `✕` to dismiss the overlay.

### 2. Standalone Popup Explorer
* Click the extension icon in the browser toolbar.
* Select a specific category from the dropdown (e.g., *Metallurgy & Materials*, *Astronomy & Jyotisha*) or leave as *All Categories*.
* Enter a query or click any of the preset topic chips (*Aryabhata*, *Iron Pillar*, *Ayurveda*, *Arthashastra*).
* Click **Explore** to retrieve grounded answers and citations.
* A live status pill in the upper right indicates whether the local backend at `http://127.0.0.1:8000` is **Online** or **Offline**.

## Troubleshooting

* **Status indicator shows "Offline"**:
  * Verify that the FastAPI backend is running:
    ```bash
    curl http://127.0.0.1:8000/health
    ```
  * Ensure no firewall is blocking localhost port 8000.
* **Extension reloads / changes**:
  * If you edit any files in `extension/`, navigate to `chrome://extensions` and click the refresh icon on the Ancient Indian Knowledge Overlay card.
