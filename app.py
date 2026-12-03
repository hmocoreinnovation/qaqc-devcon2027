"""
AI Plan Scan — Local Drag-and-Drop Web Studio (Zero extra web dependencies).

Allows anyone who clones the repository to upload any two versions of a vector
architectural PDF (or test the built-in NDA-free synthetic sample plans in 1 click)
and immediately explore the Interactive Blueprint Comparison Dashboard.
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import threading
import time
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from dotenv import load_dotenv

from generate_sample_pdfs import generate_samples
from src.pipeline import run_plan_scan

ROOT_DIR = Path(__file__).resolve().parent
RUNS_DIR = ROOT_DIR / "workspace_runs"
ASSETS_DIR = ROOT_DIR / "src" / "assets"


def _logo_uri(filename: str) -> str:
    p = ASSETS_DIR / filename
    if not p.exists():
        return ""
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def _build_upload_studio_html() -> str:
    logo_core_light = _logo_uri("logo_core_light.png")
    logo_core_dark = _logo_uri("logo_core_dark.png")
    logo_h_light = _logo_uri("logo_h_light.png")
    logo_h_dark = _logo_uri("logo_h_dark.png")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Plan Scan Studio — Upload & Compare Architectural Plans</title>
  <style>
    :root {{
      --font-body: 'Artifakt Element Book', 'Artifakt Element', Arial, Helvetica, sans-serif;
      --font-heading: 'Artifakt Element Black', 'Artifakt Element Heavy', 'Artifakt Element', Arial, Helvetica, sans-serif;
      --bg-page: #F3F5F8;
      --bg-card: #FFFFFF;
      --bg-subtle: #F8FAFC;
      --text-main: #0F172A;
      --text-secondary: #475569;
      --text-muted: #64748B;
      --border-color: #E2E8F0;
      --hmo-orange: #E55927;
      --hmo-orange-light: #FFF0E6;
      --hmo-navy: #1E293B;
      --hmo-teal: #0D9488;
    }}
    body.dark-mode {{
      --bg-page: #0B1120;
      --bg-card: #111827;
      --bg-subtle: #1E293B;
      --text-main: #F8FAFC;
      --text-secondary: #CBD5E1;
      --text-muted: #94A3B8;
      --border-color: #1E293B;
      --hmo-orange-light: rgba(229, 89, 39, 0.16);
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: var(--font-body);
      background: var(--bg-page);
      color: var(--text-main);
      line-height: 1.45;
      min-height: 100vh;
    }}
    h1, h2, h3, .overline, .topbar-title, .btn-primary, .btn-secondary, .drop-title {{
      font-family: var(--font-heading);
      font-weight: 800;
    }}
    .logo-dark {{ display: none !important; }}
    .logo-light {{ display: inline-block !important; }}
    body.dark-mode .logo-light {{ display: none !important; }}
    body.dark-mode .logo-dark {{ display: inline-block !important; }}

    .topbar {{
      background: var(--bg-card);
      border-bottom: 1px solid var(--border-color);
      padding: 12px 32px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      position: sticky;
      top: 0;
      z-index: 50;
    }}
    .topbar-left {{ display: flex; align-items: center; gap: 16px; }}
    .topbar-core-logo {{ height: 30px; width: auto; }}
    .topbar-divider {{ width: 1px; height: 22px; background: var(--border-color); }}
    .topbar-title {{ font-size: 15.5px; color: var(--text-main); }}
    .icon-btn {{
      width: 38px; height: 38px; border-radius: 9px;
      border: 1px solid var(--border-color); background: var(--bg-subtle);
      color: var(--text-main); cursor: pointer;
      display: inline-flex; align-items: center; justify-content: center;
    }}
    .icon-btn:hover {{ border-color: var(--hmo-orange); color: var(--hmo-orange); }}
    .icon-btn svg {{ width: 18px; height: 18px; fill: currentColor; }}
    .icon-sun {{ display: none; }}
    body.dark-mode .icon-moon {{ display: none; }}
    body.dark-mode .icon-sun {{ display: block; }}

    .container {{
      max-width: 1340px;
      margin: 26px auto;
      padding: 0 24px 48px;
      display: flex;
      flex-direction: column;
      gap: 24px;
    }}
    .studio-card {{
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 18px;
      padding: 32px 38px;
      box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04);
    }}
    .hero-row {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 20px;
      margin-bottom: 24px;
    }}
    .brand-line {{ display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }}
    .brand-line img {{ height: 26px; width: auto; }}
    .overline {{
      font-size: 11px; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--hmo-orange);
    }}
    h1 {{ font-size: 26px; margin-bottom: 6px; }}
    .subtitle {{ font-size: 13.5px; color: var(--text-secondary); max-width: 760px; }}

    .upload-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      margin-bottom: 22px;
    }}
    @media (max-width: 860px) {{
      .upload-grid {{ grid-template-columns: 1fr; }}
    }}
    .drop-zone {{
      border: 2px dashed var(--border-color);
      background: var(--bg-subtle);
      border-radius: 14px;
      padding: 26px 22px;
      text-align: center;
      cursor: pointer;
      transition: all 0.15s ease;
      position: relative;
    }}
    .drop-zone:hover, .drop-zone.dragover {{
      border-color: var(--hmo-orange);
      background: var(--hmo-orange-light);
    }}
    .drop-zone.has-file {{
      border-style: solid;
      border-color: var(--hmo-teal);
    }}
    .drop-badge {{
      display: inline-block;
      font-size: 10px;
      font-weight: 800;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      padding: 3px 10px;
      border-radius: 999px;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      color: var(--text-secondary);
      margin-bottom: 10px;
    }}
    .drop-title {{ font-size: 16px; margin-bottom: 6px; color: var(--text-main); }}
    .drop-hint {{ font-size: 12.5px; color: var(--text-muted); margin-bottom: 12px; }}
    .file-name-pill {{
      font-size: 12.5px;
      font-weight: 700;
      color: var(--hmo-teal);
      margin-top: 6px;
      word-break: break-all;
    }}
    .page-row {{
      margin-top: 12px;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      color: var(--text-secondary);
    }}
    .page-input {{
      width: 62px;
      padding: 4px 8px;
      border-radius: 6px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-main);
      text-align: center;
      font-weight: 700;
    }}

    .options-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 16px 20px;
      background: var(--bg-subtle);
      border: 1px solid var(--border-color);
      border-radius: 12px;
    }}
    .options-left {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 14px;
      font-size: 12.5px;
      font-weight: 700;
      color: var(--text-secondary);
    }}
    select, .api-input {{
      padding: 8px 12px;
      border-radius: 8px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-main);
      font-size: 12.5px;
      font-family: var(--font-body);
    }}
    .api-input {{ min-width: 240px; }}

    .btn-row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
    .btn-primary {{
      padding: 11px 22px;
      border-radius: 10px;
      border: none;
      background: var(--hmo-orange);
      color: #FFFFFF;
      font-size: 13px;
      cursor: pointer;
      transition: all 0.15s;
    }}
    .btn-primary:hover:not(:disabled) {{ background: #D04B1B; transform: translateY(-1px); }}
    .btn-primary:disabled {{ opacity: 0.55; cursor: not-allowed; }}

    .btn-secondary {{
      padding: 10px 16px;
      border-radius: 10px;
      border: 1.5px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-main);
      font-size: 12.5px;
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.15s;
    }}
    .btn-secondary:hover {{ border-color: var(--hmo-orange); color: var(--hmo-orange); }}

    .status-banner {{
      display: none;
      margin-top: 18px;
      padding: 14px 18px;
      border-radius: 12px;
      border: 1px solid var(--border-color);
      background: var(--bg-subtle);
      font-size: 13px;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
    }}
    .spinner {{
      width: 18px; height: 18px;
      border: 3px solid var(--border-color);
      border-top-color: var(--hmo-orange);
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
      display: inline-block;
      vertical-align: middle;
      margin-right: 8px;
    }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}

    .viewer-iframe-card {{
      display: none;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 18px;
      overflow: hidden;
      box-shadow: 0 6px 24px rgba(15, 23, 42, 0.06);
    }}
    .viewer-iframe-header {{
      padding: 14px 24px;
      background: var(--bg-subtle);
      border-bottom: 1px solid var(--border-color);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}
    iframe#resultFrame {{
      width: 100%;
      height: 860px;
      border: none;
      display: block;
      background: #F3F5F8;
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-left">
      <img src="{logo_core_light}" alt="Core Innovation" class="topbar-core-logo logo-light" />
      <img src="{logo_core_dark}" alt="Core Innovation" class="topbar-core-logo logo-dark" />
      <div class="topbar-divider"></div>
      <span class="topbar-title">AI Plan Scan Studio · QA/QC DevCon 2027 Demo</span>
    </div>
    <div>
      <button class="icon-btn" onclick="document.body.classList.toggle('dark-mode')" title="Toggle Night / Light Mode">
        <svg class="icon-moon" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        <svg class="icon-sun" viewBox="0 0 24 24"><path d="M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0-5a1 1 0 0 1 1 1v2a1 1 0 1 1-2 0V3a1 1 0 0 1 1-1zm0 16a1 1 0 0 1 1 1v2a1 1 0 1 1-2 0v-2a1 1 0 0 1 1-1zm9-7h-2a1 1 0 1 1 0-2h2a1 1 0 1 1 0 2zM5 13H3a1 1 0 1 1 0-2h2a1 1 0 1 1 0 2z"/></svg>
      </button>
    </div>
  </header>

  <main class="container">
    <section class="studio-card">
      <div class="hero-row">
        <div>
          <div class="brand-line">
            <img src="{logo_h_light}" alt="H" class="logo-light" />
            <img src="{logo_h_dark}" alt="H" class="logo-dark" />
            <span class="overline">100% LOCAL VECTOR BLUEPRINT DIFF & AI REVISION COMPARATOR</span>
          </div>
          <h1>Upload Two Architectural PDF Versions to Compare</h1>
          <p class="subtitle">
            Drop your Baseline (Past) and Revised (Current) vector PDF sheets below—or launch the built-in NDA-free synthetic sample plans in one click. All vector extraction and 300 DPI cropping execute locally on your machine.
          </p>
        </div>
        <div>
          <button class="btn-secondary" onclick="runSampleDemo()">
            ⚡ Try 1-Click Sample Demo (Rev A vs Rev B)
          </button>
        </div>
      </div>

      <div class="upload-grid">
        <!-- Old / Baseline PDF Dropzone -->
        <div class="drop-zone" id="dropOld" onclick="document.getElementById('fileOld').click()">
          <span class="drop-badge">STEP 1 · PAST / BASELINE PLAN</span>
          <div class="drop-title">Drop Baseline PDF Here (or Click to Browse)</div>
          <div class="drop-hint">Vector CAD / BIM PDF export (e.g., Rev A / Past Version)</div>
          <input type="file" id="fileOld" accept=".pdf,application/pdf" style="display:none" onchange="handleFileSelect('old', this.files[0])" />
          <div class="file-name-pill" id="labelOld">No file selected</div>
          <div class="page-row" onclick="event.stopPropagation()">
            <span>Page #:</span>
            <input type="number" id="pageOld" class="page-input" min="1" value="1" />
          </div>
        </div>

        <!-- New / Revised PDF Dropzone -->
        <div class="drop-zone" id="dropNew" onclick="document.getElementById('fileNew').click()">
          <span class="drop-badge">STEP 2 · CURRENT / REVISED PLAN</span>
          <div class="drop-title">Drop Revised PDF Here (or Click to Browse)</div>
          <div class="drop-hint">Updated revision of the same sheet (e.g., Rev B / Current Version)</div>
          <input type="file" id="fileNew" accept=".pdf,application/pdf" style="display:none" onchange="handleFileSelect('new', this.files[0])" />
          <div class="file-name-pill" id="labelNew">No file selected</div>
          <div class="page-row" onclick="event.stopPropagation()">
            <span>Page #:</span>
            <input type="number" id="pageNew" class="page-input" min="1" value="1" />
          </div>
        </div>
      </div>

      <div class="options-bar">
        <div class="options-left">
          <label>
            Analysis Mode:&nbsp;
            <select id="modeSelect" onchange="toggleApiKeyField()">
              <option value="dry_run">Vector & Visual Diff Only (Instant · 100% Offline · No AI Key)</option>
              <option value="ollama">Local Vision AI via Ollama (100% Offline · qwen2.5vl:7b)</option>
              <option value="gemini">Google Gemini Multimodal AI (Cloud API)</option>
            </select>
          </label>
          <input type="password" id="geminiKeyInput" class="api-input" placeholder="Optional: Paste GEMINI_API_KEY (or set in .env)" style="display:none;" />
        </div>

        <div class="btn-row">
          <button class="btn-primary" id="btnCompare" onclick="runUploadedComparison()">
            Compare Architectural Plans →
          </button>
        </div>
      </div>

      <div class="status-banner" id="statusBanner"></div>
    </section>

    <section class="viewer-iframe-card" id="viewerCard">
      <div class="viewer-iframe-header">
        <div>
          <span class="overline">LIVE COMPARISON RESULT</span>
          <div style="font-size:15px; font-weight:800;" id="resultSummaryTitle">Interactive Blueprint Comparator</div>
        </div>
        <div class="btn-row" id="resultActionLinks"></div>
      </div>
      <iframe id="resultFrame" title="Interactive Blueprint Comparator"></iframe>
    </section>
  </main>

  <script>
    let selectedFiles = {{ old: null, new: null }};

    ['Old', 'New'].forEach(kind => {{
      const zone = document.getElementById('drop' + kind);
      const key = kind.toLowerCase();
      zone.addEventListener('dragover', (e) => {{ e.preventDefault(); zone.classList.add('dragover'); }});
      zone.addEventListener('dragleave', () => zone.classList.remove('dragover'));
      zone.addEventListener('drop', (e) => {{
        e.preventDefault();
        zone.classList.remove('dragover');
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {{
          handleFileSelect(key, e.dataTransfer.files[0]);
        }}
      }});
    }});

    function handleFileSelect(key, file) {{
      if (!file) return;
      selectedFiles[key] = file;
      const cap = key === 'old' ? 'Old' : 'New';
      document.getElementById('label' + cap).textContent = `✓ ${{file.name}} (${{(file.size / 1024).toFixed(1)}} KB)`;
      document.getElementById('drop' + cap).classList.add('has-file');
    }}

    function toggleApiKeyField() {{
      const mode = document.getElementById('modeSelect').value;
      document.getElementById('geminiKeyInput').style.display = mode === 'gemini' ? 'inline-block' : 'none';
    }}

    function fileToBase64(file) {{
      return new Promise((resolve, reject) => {{
        const reader = new FileReader();
        reader.onload = () => {{
          const res = String(reader.result || '');
          const comma = res.indexOf(',');
          resolve(comma >= 0 ? res.slice(comma + 1) : res);
        }};
        reader.onerror = reject;
        reader.readAsDataURL(file);
      }});
    }}

    function setStatus(html, show = true) {{
      const el = document.getElementById('statusBanner');
      el.style.display = show ? 'flex' : 'none';
      el.innerHTML = html;
    }}

    async function runUploadedComparison() {{
      if (!selectedFiles.old || !selectedFiles.new) {{
        setStatus('<span style="color:#E11D48; font-weight:700;">Please select both a Baseline PDF and a Revised PDF (or click "Try 1-Click Sample Demo" above).</span>');
        return;
      }}
      const btn = document.getElementById('btnCompare');
      btn.disabled = true;
      setStatus('<div><span class="spinner"></span><strong>Scanning vector geometry, clustering spatial diffs, and rendering 300 DPI overlays...</strong></div>');

      try {{
        const [oldB64, newB64] = await Promise.all([
          fileToBase64(selectedFiles.old),
          fileToBase64(selectedFiles.new)
        ]);
        const mode = document.getElementById('modeSelect').value;
        const payload = {{
          useSample: false,
          oldName: selectedFiles.old.name,
          newName: selectedFiles.new.name,
          oldB64,
          newB64,
          oldPage: Math.max(0, (parseInt(document.getElementById('pageOld').value, 10) || 1) - 1),
          newPage: Math.max(0, (parseInt(document.getElementById('pageNew').value, 10) || 1) - 1),
          mode,
          geminiApiKey: document.getElementById('geminiKeyInput').value || ''
        }};
        await submitScanRequest(payload);
      }} catch (err) {{
        setStatus(`<span style="color:#E11D48; font-weight:700;">Error: ${{err.message || err}}</span>`);
      }} finally {{
        btn.disabled = false;
      }}
    }}

    async function runSampleDemo() {{
      const btn = document.getElementById('btnCompare');
      btn.disabled = true;
      setStatus('<div><span class="spinner"></span><strong>Running built-in synthetic demo (DevCon2027_Lab_Plan Rev A vs Rev B)...</strong></div>');
      try {{
        const mode = document.getElementById('modeSelect').value;
        await submitScanRequest({{
          useSample: true,
          oldPage: 0,
          newPage: 0,
          mode,
          geminiApiKey: document.getElementById('geminiKeyInput').value || ''
        }});
      }} catch (err) {{
        setStatus(`<span style="color:#E11D48; font-weight:700;">Error: ${{err.message || err}}</span>`);
      }} finally {{
        btn.disabled = false;
      }}
    }}

    async function submitScanRequest(payload) {{
      const resp = await fetch('/api/compare', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify(payload)
      }});
      const data = await resp.json();
      if (!resp.ok || data.error) {{
        throw new Error(data.error || 'Comparison failed');
      }}

      let warnHtml = data.aiWarning ? `<div style="font-size:11.5px; color:var(--text-muted); margin-top:4px;">Note: ${{data.aiWarning}}</div>` : '';
      setStatus(`
        <div>
          <strong style="color:var(--hmo-teal);">✓ Scan Complete in ${{data.elapsedSec}}s</strong> ·
          Detected <strong>${{data.clustersCount}} spatial cluster(s)</strong>
          (Vector Paths: -${{data.removedPaths}}/+${{data.addedPaths}} · Words: -${{data.removedWords}}/+${{data.addedWords}})
          ${{warnHtml}}
        </div>
      `);

      document.getElementById('resultSummaryTitle').textContent =
        `${{data.oldName}} → ${{data.newName}} (${{data.clustersCount}} Change Clusters)`;
      document.getElementById('resultActionLinks').innerHTML = `
        <a class="btn-secondary" href="${{data.viewerUrl}}" target="_blank">↗ Open Fullscreen in New Tab</a>
        <a class="btn-secondary" href="${{data.viewerUrl}}" download="PlanDiff_${{data.runId}}.html">⬇ Download Standalone HTML</a>
        <a class="btn-secondary" href="${{data.markdownUrl}}" download="RevisionReport_${{data.runId}}.md">⬇ Markdown</a>
        <a class="btn-secondary" href="${{data.jsonUrl}}" download="RevisionReport_${{data.runId}}.json">⬇ JSON</a>
      `;

      const card = document.getElementById('viewerCard');
      const frame = document.getElementById('resultFrame');
      card.style.display = 'block';
      frame.src = data.viewerUrl;
      card.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
    }}
  </script>
</body>
</html>
"""


class PlanScanRequestHandler(BaseHTTPRequestHandler):
    """Lightweight HTTP handler serving the Upload Studio and `/api/compare` endpoint."""

    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep console output concise and clean
        print(f"[WebStudio] {self.address_string()} - {fmt % args}")

    def _send_json(self, status: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        route = parsed.path

        if route in ("/", "/index.html"):
            html_bytes = _build_upload_studio_html().encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)
            return

        if route.startswith("/runs/"):
            rel = route[len("/runs/") :]
            target = (RUNS_DIR / rel).resolve()
            if not str(target).startswith(str(RUNS_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "Artifact not found")
                return
            mime, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/compare":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint"})
            return

        try:
            content_len = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_len)
            req = json.loads(raw_body.decode("utf-8"))

            run_id = uuid.uuid4().hex[:10]
            run_dir = RUNS_DIR / run_id
            uploads_dir = run_dir / "inputs"
            output_dir = run_dir / "output"
            uploads_dir.mkdir(parents=True, exist_ok=True)

            t0 = time.perf_counter()

            if req.get("useSample"):
                sample_a, sample_b = generate_samples(ROOT_DIR / "samples")
                old_pdf_path = sample_a
                new_pdf_path = sample_b
                old_name = sample_a.name
                new_name = sample_b.name
            else:
                old_name = Path(req.get("oldName") or "baseline.pdf").name
                new_name = Path(req.get("newName") or "revised.pdf").name
                old_pdf_path = uploads_dir / f"old_{old_name}"
                new_pdf_path = uploads_dir / f"new_{new_name}"
                old_pdf_path.write_bytes(base64.b64decode(req["oldB64"]))
                new_pdf_path.write_bytes(base64.b64decode(req["newB64"]))

            mode = str(req.get("mode") or "dry_run").lower()
            dry_run = mode == "dry_run"
            provider = "gemini" if mode == "gemini" else "ollama"

            artifacts = run_plan_scan(
                old_pdf=old_pdf_path,
                new_pdf=new_pdf_path,
                output_dir=output_dir,
                old_page=int(req.get("oldPage") or 0),
                new_page=int(req.get("newPage") or 0),
                provider=provider,
                dry_run=dry_run,
                gemini_api_key_override=req.get("geminiApiKey") or None,
                open_viewer=False,
            )
            elapsed = round(time.perf_counter() - t0, 2)
            dr = artifacts.diff_result

            self._send_json(
                HTTPStatus.OK,
                {
                    "runId": run_id,
                    "oldName": old_name,
                    "newName": new_name,
                    "elapsedSec": elapsed,
                    "clustersCount": len(dr.clusters),
                    "removedPaths": dr.removed_drawings_count,
                    "addedPaths": dr.added_drawings_count,
                    "removedWords": dr.removed_words_count,
                    "addedWords": dr.added_words_count,
                    "aiUsed": artifacts.ai_used,
                    "aiWarning": artifacts.ai_warning,
                    "viewerUrl": f"/runs/{run_id}/output/interactive_viewer.html",
                    "markdownUrl": f"/runs/{run_id}/output/revision_report.md",
                    "jsonUrl": f"/runs/{run_id}/output/revision_report.json",
                },
            )
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="AI Plan Scan — Local Web Upload Studio")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8080, help="Port number (default: 8080)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser automatically on startup")
    args = parser.parse_args()

    # Ensure synthetic NDA-free sample PDFs exist ready for 1-click demo
    generate_samples(ROOT_DIR / "samples")

    server = ThreadingHTTPServer((args.host, args.port), PlanScanRequestHandler)
    url = f"http://{args.host}:{args.port}"
    print("============================================================")
    print("  AI Plan Scan Studio — QA/QC DevCon 2027 Demo")
    print(f"  Local URL : {url}")
    print("  Privacy   : 100% Local Vector Extraction & Cropping")
    print("  Press Ctrl+C to stop the server.")
    print("============================================================")

    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down AI Plan Scan Studio...")
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
