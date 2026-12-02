import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT_DIR = ROOT / "extension"


def test_manifest_structure():
    manifest_path = EXT_DIR / "manifest.json"
    assert manifest_path.exists()
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert data["manifest_version"] == 3
    assert data["name"] == "Ancient Indian Knowledge Overlay"
    assert "background" in data
    assert "content_scripts" in data
    assert "action" in data
    assert "http://127.0.0.1:8000/*" in data["host_permissions"]


def test_extension_files_exist_and_non_empty():
    required_files = [
        EXT_DIR / "manifest.json",
        EXT_DIR / "background.js",
        EXT_DIR / "content-script.js",
        EXT_DIR / "ui" / "popup.html",
        EXT_DIR / "ui" / "popup.css",
        EXT_DIR / "ui" / "popup.js",
        EXT_DIR / "ui" / "overlay.css",
    ]
    for p in required_files:
        assert p.exists(), f"Missing extension file: {p}"
        assert p.stat().st_size > 50, f"Extension file unexpectedly small/empty: {p}"


def test_javascript_syntax():
    js_files = [
        EXT_DIR / "background.js",
        EXT_DIR / "content-script.js",
        EXT_DIR / "ui" / "popup.js",
    ]
    for js_path in js_files:
        res = subprocess.run(["node", "-c", str(js_path)], capture_output=True, text=True)
        assert res.returncode == 0, f"Syntax error in {js_path}:\n{res.stderr}"


def test_popup_html_elements():
    html_path = EXT_DIR / "ui" / "popup.html"
    content = html_path.read_text(encoding="utf-8")
    assert 'id="query-input"' in content
    assert 'id="search-btn"' in content
    assert 'id="category-select"' in content
    assert 'id="result-container"' in content
    assert 'id="sources-list"' in content
    assert 'id="backend-status-pill"' in content
