<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="src/assets/logo_core_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="src/assets/logo_core_light.png">
    <img alt="Grupo Hermosillo — Core Innovation" src="src/assets/logo_core_light.png" height="64">
  </picture>

  <h1>AI Plan Scan — Vector PDF Architectural Revision Comparator</h1>

  <p>
    <strong>QA/QC DevCon 2027 Demo Suite · Ecosistema Core Innovation (Grupo Hermosillo)</strong><br>
    Repository: <a href="https://github.com/hmocoreinnovation/qaqc-devcon2027">https://github.com/hmocoreinnovation/qaqc-devcon2027</a>
  </p>
</div>

**AI Plan Scan** is a lightweight, privacy-first architectural QA/QC tool and Python library that compares **two revisions of a vector CAD/BIM PDF blueprint**, isolates geometric linework and text differences into spatial clusters, renders **300 DPI Red/Green visual diff overlays**, and generates a **self-contained Interactive HTML Blueprint Comparison Dashboard**—optionally enriched with semantic architectural review via a **100% local Vision-Language Model (Ollama)** or the **Google Gemini API**.

---

## Key Capabilities

- **Deterministic Vector & Text Diffing (`PyMuPDF`)**: Extracts 100,000+ vector primitives and selectable words directly from CAD/Revit PDF exports, filtering unchanged geometry and clustering modifications spatially.
- **Real-Time Interactive Blueprint Comparator (`viewer.py`)**: Generates a standalone, zero-dependency HTML dashboard featuring:
  - **⇔ Before / After Swipe Slider**: Smoothly drag a split divider between the Past and Revised sheets (Full Sheet or 300 DPI cluster crops).
  - **◈ Red / Green Vector Diff Overlay**: Highlights removed ink in **Red**, added ink in **Emerald Green**, and unchanged context in muted slate gray.
  - **◐ Onion-Skin Opacity Blend**: Fade the revised blueprint over the baseline sheet to verify wall/column alignments.
  - **Interactive Hotspots, Pan & Zoom**: Click any orange cluster callout directly on the full sheet to jump into its 300 DPI crop; scroll to zoom up to `500%`.
  - **CSV & Print/PDF Export + Light/Night Mode**.
- **Drag-and-Drop Web Upload Studio (`app.py`)**: Upload any two versions of a PDF blueprint in your browser—or click **⚡ Try 1-Click Sample Demo** using the included **100% synthetic, NDA-free sample blueprints**.
- **Three Flexible Modes**:
  1. **Vector & Visual Diff Only (`--dry-run`)**: 100% offline, runs in ~2–3 seconds, requires **no AI model or API key**.
  2. **100% Local AI (`--provider ollama`)**: Keeps confidential blueprints strictly on-device using `qwen2.5vl:7b` or `llama3.2-vision`.
  3. **Cloud Multimodal AI (`--provider gemini`)**: Uses Google's `google-genai` SDK with structured Pydantic outputs.

---

## Quickstart (60 Seconds)

```bash
# 1. Clone the repository
git clone https://github.com/hmocoreinnovation/qaqc-devcon2027.git
cd qaqc-devcon2027

# 2. Create a virtual environment & install dependencies
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt

# 3. Launch the Interactive Drag-and-Drop Web Studio
python app.py
```

Your browser will automatically open **`http://127.0.0.1:8080`**, where you can:
- Click **`⚡ Try 1-Click Sample Demo (Rev A vs Rev B)`** to test immediately with synthetic blueprints, **or**
- Drag and drop **your own Baseline `.pdf` and Revised `.pdf`** files to compare them live!

> For detailed Windows/macOS/Linux setup, Ollama & Gemini configuration, and troubleshooting, see **[INSTALL_AND_DEMO_GUIDE.md](INSTALL_AND_DEMO_GUIDE.md)**.

---

## Three Ways to Use & Integrate

### 1. Interactive Web Studio (Drag & Drop Two PDFs)
```bash
python app.py --port 8080
```

### 2. Command-Line Interface (CLI)
Compare any two PDF files (or two pages inside a multi-page PDF) directly from the terminal:

```bash
# Run on the included synthetic NDA-free sample plans (no AI key needed):
python -m src.main --dry-run --open-viewer

# Compare your own two PDF revisions (Vector + Visual Diff Only):
python -m src.main --old-pdf "path/to/Plan_Rev1.pdf" --new-pdf "path/to/Plan_Rev2.pdf" --dry-run --open-viewer

# Compare with 100% Local Ollama Vision AI:
ollama pull qwen2.5vl:7b
python -m src.main --old-pdf "path/to/Plan_Rev1.pdf" --new-pdf "path/to/Plan_Rev2.pdf" --provider ollama --open-viewer

# Compare with Google Gemini API (configure GEMINI_API_KEY in .env):
python -m src.main --old-pdf "path/to/Plan_Rev1.pdf" --new-pdf "path/to/Plan_Rev2.pdf" --provider gemini --open-viewer
```

### 3. Incorporate as a Python Module in Your Own Tools
Import `run_plan_scan` from `src.pipeline` to embed blueprint diffing into custom BIM/CAD QA/QC pipelines, Revit automation hooks, or MCP servers:

```python
from src.pipeline import run_plan_scan

artifacts = run_plan_scan(
    old_pdf="samples/DevCon2027_Lab_Plan_RevA.pdf",
    new_pdf="samples/DevCon2027_Lab_Plan_RevB.pdf",
    output_dir="output/my_audit",
    dry_run=True,          # Set False to enable Ollama or Gemini AI commentary
    provider="ollama",     # "ollama" (local) or "gemini" (cloud)
    open_viewer=True,      # Opens interactive_viewer.html in browser
)

print(f"Detected {len(artifacts.diff_result.clusters)} change clusters!")
print(f"Standalone HTML Viewer: {artifacts.html_viewer_path}")
print(f"Structured JSON Report: {artifacts.json_report_path}")
```

---

## Project Architecture

```text
qaqc-devcon2027/
├── app.py                        # Local Drag-and-Drop Web Studio (zero extra web dependencies)
├── generate_sample_pdfs.py       # Script that builds 100% synthetic NDA-free sample plans
├── samples/                      # Pre-generated synthetic vector plans (Rev A & Rev B)
│   ├── DevCon2027_Lab_Plan_RevA.pdf
│   └── DevCon2027_Lab_Plan_RevB.pdf
├── src/
│   ├── extractor.py              # PyMuPDF vector path and selectable word extraction
│   ├── differ.py                 # Spatial diffing, noise filtering & bounding-box clustering
│   ├── renderer.py               # 300 DPI cropping & Red/Green visual diff overlays
│   ├── analyzer.py               # Optional AI semantic review (Ollama local & Google Gemini)
│   ├── viewer.py                 # Self-contained Interactive HTML Blueprint Comparator
│   ├── pipeline.py               # Reusable Python SDK entry point (run_plan_scan)
│   └── main.py                   # CLI entry point
├── .env.example                  # Clean environment template (no secrets)
├── .gitignore                    # Blocks real *.pdf files, uploads, output/, and .env
├── requirements.txt              # Minimal Python dependencies
└── INSTALL_AND_DEMO_GUIDE.md     # Step-by-step installation & usage instructions
```

---

## Privacy, Security & NDA Safeguards

1. **Zero Confidential Blueprints Included**: The `samples/` directory contains 100% mathematically generated synthetic geometry created by `generate_sample_pdfs.py`.
2. **Git-Ignored User Files**: `.gitignore` blocks all `*.pdf` files outside `samples/`, as well as `workspace_runs/`, `output/`, and `.env`, ensuring real project blueprints and API keys are never accidentally committed.
3. **100% Offline Execution**: Both `Vector & Visual Diff Only` mode and `Ollama` mode process every pixel and vector path strictly on `localhost`.
