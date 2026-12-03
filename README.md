<a id="readme-top"></a>
<div align="center">

<picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/media/banner.jpg"><img src="docs/media/banner.webp" alt="AI Plan Scan — Vector PDF Architectural Revision Comparator. QA/QC DevCon 2027 Demo Suite by Ecosistema Core Innovation, Grupo Hermosillo." width="100%"></picture>

**QA/QC DevCon 2027 Demo Suite · Ecosistema Core Innovation (Grupo Hermosillo)**<br>
<sub>Repository: <a href="https://github.com/hmocoreinnovation/qaqc-devcon2027">https://github.com/hmocoreinnovation/qaqc-devcon2027</a></sub>

<a href="#quickstart-60-seconds"><img src="docs/media/readme/btn-quickstart.png" alt="Run the 60-second quickstart" height="44"></a>&nbsp;&nbsp;<a href="INSTALL_AND_DEMO_GUIDE.md"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/readme/btn-guide-dark.png"><img src="docs/media/readme/btn-guide-light.png" alt="Install and demo guide" height="44"></picture></a>

[Key capabilities](#key-capabilities) · [How it works](#how-it-works) · [Quickstart](#quickstart-60-seconds) · [Three ways to use](#three-ways-to-use--integrate) · [Key code](#key-code) · [Architecture](#project-architecture) · [Privacy](#privacy-security--nda-safeguards)

</div>

<table align="center"><tr>
<td align="center" width="20%"><h3>3</h3><sub>ANALYSIS&nbsp;MODES</sub></td>
<td align="center" width="20%"><h3>3</h3><sub>WAYS&nbsp;TO&nbsp;USE</sub></td>
<td align="center" width="20%"><h3>10</h3><sub>SOURCE&nbsp;FILES</sub></td>
<td align="center" width="20%"><h3>4,138</h3><sub>LINES&nbsp;OF&nbsp;PYTHON</sub></td>
<td align="center" width="20%"><h3>300</h3><sub>DPI&nbsp;DIFF&nbsp;CROPS</sub></td>
</tr></table>

## Overview

**AI Plan Scan** is a lightweight, privacy-first architectural QA/QC tool and Python library that compares **two revisions of a vector CAD/BIM PDF blueprint**, isolates geometric linework and text differences into spatial clusters, renders **300 DPI Red/Green visual diff overlays**, and generates a **self-contained Interactive HTML Blueprint Comparison Dashboard**—optionally enriched with semantic architectural review via a **100% local Vision-Language Model (Ollama)** or the **Google Gemini API**.

- **Stack:** Python with PyMuPDF, Pillow, NumPy and Pydantic; Ollama or the Google Gen AI SDK for the optional AI review
- **Sample data:** two synthetic, NDA-free vector plans in [`samples/`](samples/), built by [`generate_sample_pdfs.py`](generate_sample_pdfs.py)

## Demo

<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/media/poster.jpg"><img src="docs/media/preview.webp" alt="The interactive comparator on the included sample plans: the swipe slider moves across the full sheet, the view switches to the red/green diff overlay, opens Cluster 01 at 300 DPI and blends the two revisions in onion-skin mode." width="100%"></picture></p>

<sub>Recorded from this repository's own output: the vector-only run (no AI model, no API key) on the two synthetic sample plans finds 5 change clusters. The swipe slider crosses the full sheet, then the red/green overlay, Cluster 01 at 300 DPI and the onion-skin blend.</sub>

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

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

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

## How it works

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/media/diagram-dark.png"><img src="docs/media/diagram-light.png" alt="How it works: PyMuPDF extraction (vector paths and selectable words from both PDF revisions), then Spatial diff (unchanged elements drop out; changes merge into clusters), then 300 DPI renders (before, after and red/green crops per cluster), then Optional AI review (local Ollama or the Google Gemini API), then the Interactive HTML comparator (swipe, overlay and onion skin, plus JSON and Markdown reports)." width="100%"></picture>

Step 4 is optional: `--dry-run` skips it, `--provider ollama` runs it on this machine, and `--provider gemini` calls the Gemini API.

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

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

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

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

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

## Key code

From the files listed under [Project Architecture](#project-architecture):

<details>
<summary><b>Unchanged words drop out: anything without a twin in the other revision is a change.</b> <code>differ.py</code>, lines 181-182</summary>

```python
removed_word_sigs = set(old_word_map.keys()) - set(new_word_map.keys())
added_word_sigs = set(new_word_map.keys()) - set(old_word_map.keys())
```

[View lines 181-182 on GitHub](src/differ.py#L181-L182)

</details>

<details>
<summary><b>Changes within 40 points merge, pass after pass, until no two clusters touch.</b> <code>differ.py</code>, lines 222-242</summary>

```python
merged = True
while merged:
    merged = False
    new_groups: List[Dict[str, Any]] = []
    used = [False] * len(groups)
    for i in range(len(groups)):
        if used[i]:
            continue
        cur_bbox = groups[i]["bbox"]
        cur_items = list(groups[i]["items"])
        used[i] = True
        for j in range(i + 1, len(groups)):
            if used[j]:
                continue
            if _boxes_within_distance(cur_bbox, groups[j]["bbox"], cluster_distance):
                cur_bbox = _union_bbox(cur_bbox, groups[j]["bbox"])
                cur_items.extend(groups[j]["items"])
                used[j] = True
                merged = True
        new_groups.append({"bbox": cur_bbox, "items": cur_items})
    groups = new_groups
```

[View lines 222-242 on GitHub](src/differ.py#L222-L242)

</details>

<details>
<summary><b>Red is removed ink, green is added ink, grey is unchanged.</b> <code>renderer.py</code>, lines 39-54</summary>

```python
b_ink = b_arr < 220
a_ink = a_arr < 220

removed_mask = b_ink & (~a_ink)
added_mask = a_ink & (~b_ink)
unchanged_ink = b_ink & a_ink

h, w = b_arr.shape
out = np.full((h, w, 3), 255, dtype=np.uint8)

# Unchanged drawing lines in muted slate gray so colored diffs stand out
out[unchanged_ink] = [150, 155, 165]
# Removed ink in bright red
out[removed_mask] = [220, 38, 38]
# Added ink in vibrant emerald/green
out[added_mask] = [5, 150, 105]
```

[View lines 39-54 on GitHub](src/renderer.py#L39-L54)

</details>

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

## Design decisions

- **Exact matching, no guesswork.** Words match on position (rounded to 0.1 pt) and text; vector paths also on item count, stroke, fill, line width, layer and path types. Anything without a twin in the other revision counts as a change. [`extractor.py`](src/extractor.py) · [`differ.py`](src/differ.py)
- **Clusters by distance.** Two changes whose boxes come within 40 points (the default `cluster_distance`) join one cluster, and merging repeats until no clusters touch. [`differ.py`](src/differ.py)
- **Pixels back up the vectors.** Each cluster is rendered before and after at 300 DPI; ink darker than 220 on a grey scale is compared pixel by pixel. [`renderer.py`](src/renderer.py)
- **AI is optional and fails soft.** If Ollama is not running or no Gemini key is set, the run keeps the deterministic diff and records a warning instead of stopping. [`pipeline.py`](src/pipeline.py)
- **Vector PDFs only.** A page with no selectable vector paths or text is rejected with a message asking for CAD/BIM exports rather than flat raster scans. [`pipeline.py`](src/pipeline.py)

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

## Project Architecture

<details>
<summary>Folder tree</summary>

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

</details>

| File | Language | Lines | Role |
| --- | --- | --: | --- |
| [`app.py`](app.py) | Python | 733 | Local Drag-and-Drop Web Studio (zero extra web dependencies) |
| [`generate_sample_pdfs.py`](generate_sample_pdfs.py) | Python | 259 | Script that builds 100% synthetic NDA-free sample plans |
| [`extractor.py`](src/extractor.py) | Python | 171 | PyMuPDF vector path and selectable word extraction |
| [`differ.py`](src/differ.py) | Python | 341 | Spatial diffing, noise filtering & bounding-box clustering |
| [`renderer.py`](src/renderer.py) | Python | 135 | 300 DPI cropping & Red/Green visual diff overlays |
| [`analyzer.py`](src/analyzer.py) | Python | 397 | Optional AI semantic review (Ollama local & Google Gemini) |
| [`viewer.py`](src/viewer.py) | Python | 1,764 | Self-contained Interactive HTML Blueprint Comparator |
| [`pipeline.py`](src/pipeline.py) | Python | 150 | Reusable Python SDK entry point (run_plan_scan) |
| [`main.py`](src/main.py) | Python | 187 | CLI entry point |

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

## Screenshots

<table>
<tr>
<td width="50%" valign="top"><img src="docs/media/readme/fig-1.jpg" alt="The AI Plan Scan Studio upload page: two drop zones for the baseline and revised PDF, the analysis mode menu and the Try 1-Click Sample Demo button." width="100%"><br><sub><b>Fig. 1</b> The Web Upload Studio (<code>python app.py</code>): two drop zones, the analysis mode and the 1-click sample demo.</sub></td>
<td width="50%" valign="top"><img src="docs/media/readme/fig-2.jpg" alt="The comparator's summary for the sample plans: 5 clusters, 85% unchanged base geometry and one row per change cluster with its vector and text deltas." width="100%"><br><sub><b>Fig. 2</b> The comparator's summary for the sample plans: 5 change clusters, each with its vector and text deltas.</sub></td>
</tr>
<tr>
<td width="50%" valign="top"><img src="docs/media/readme/fig-3.jpg" alt="The swipe slider on the full sheet, with the five change clusters boxed in orange." width="100%"><br><sub><b>Fig. 3</b> Swipe slider on the full sheet, every cluster boxed in orange.</sub></td>
<td width="50%" valign="top"><img src="docs/media/readme/fig-4.jpg" alt="Cluster 01 at 300 DPI in the red/green overlay: a moved wall and room label in red and green, with the word-level changes listed beside it." width="100%"><br><sub><b>Fig. 4</b> Cluster 01 at 300 DPI in the red/green overlay, with its word-level changes listed beside it.</sub></td>
</tr>
</table>

<sub>All four from the synthetic sample plans in <code>samples/</code>, vector-only run.</sub>

<div align="right"><sub><a href="#readme-top">Back to top</a></sub></div>

## Privacy, Security & NDA Safeguards

1. **Zero Confidential Blueprints Included**: The `samples/` directory contains 100% mathematically generated synthetic geometry created by `generate_sample_pdfs.py`.
2. **Git-Ignored User Files**: `.gitignore` blocks all `*.pdf` files outside `samples/`, as well as `workspace_runs/`, `output/`, and `.env`, ensuring real project blueprints and API keys are never accidentally committed.
3. **100% Offline Execution**: Both `Vector & Visual Diff Only` mode and `Ollama` mode process every pixel and vector path strictly on `localhost`.

## References

1. [PyMuPDF documentation](https://pymupdf.readthedocs.io/en/latest/), Artifex
2. [PyMuPDF: the Page class (`get_drawings`, `get_text`, `get_pixmap`)](https://pymupdf.readthedocs.io/en/latest/page.html), Artifex
3. [PyMuPDF: drawing and graphics recipes](https://pymupdf.readthedocs.io/en/latest/recipes-drawing-and-graphics.html), Artifex
4. [Qwen2.5-VL in the Ollama library](https://ollama.com/library/qwen2.5vl), Ollama
5. [Google Gen AI SDK for Python](https://googleapis.github.io/python-genai/), Google
6. [Gemini API: structured output](https://ai.google.dev/gemini-api/docs/structured-output), Google

## Related classes

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/hmocoreinnovation/revitmcp-devcon2027"><img src="docs/media/readme/related-revitmcp.jpg" alt="Revit MCP — BIM Model Health & Template Compliance Tool" width="100%"></a><br><b><a href="https://github.com/hmocoreinnovation/revitmcp-devcon2027">Revit MCP — BIM Model Health & Template Compliance Tool</a></b><br><sub><a href="https://github.com/hmocoreinnovation/revitmcp-devcon2027">Code on GitHub</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/hmocoreinnovation/formamcp-devcon2027"><img src="docs/media/readme/related-formamcp.jpg" alt="Implementing an MCP for Autodesk FORMA: Automating users’ requests in seconds." width="100%"></a><br><b><a href="https://github.com/hmocoreinnovation/formamcp-devcon2027">Implementing an MCP for Autodesk FORMA: Automating users’ requests in seconds.</a></b><br><sub><a href="https://github.com/hmocoreinnovation/formamcp-devcon2027">Code on GitHub</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://formaspatialgraph-devcon2027.pages.dev"><img src="docs/media/readme/related-formasptialgraph.jpg" alt="Spot Red Flags in Autodesk Forma with 2D and 3D Activity Embeddings" width="100%"></a><br><b><a href="https://formaspatialgraph-devcon2027.pages.dev">Spot Red Flags in Autodesk Forma with 2D and 3D Activity Embeddings</a></b><br><sub><a href="https://github.com/hmocoreinnovation/formasptialgraph-devcon2027">Code on GitHub</a></sub></td>
<td width="50%" valign="top"><a href="https://immersiveviewer-devcon2027.pages.dev"><img src="docs/media/readme/related-immersiveviewer.jpg" alt="Immersive Viewer: Create Forma Issues Inside Unreal Engine with the Model Coordination API" width="100%"></a><br><b><a href="https://immersiveviewer-devcon2027.pages.dev">Immersive Viewer: Create Forma Issues Inside Unreal Engine with the Model Coordination API</a></b><br><sub><a href="https://github.com/hmocoreinnovation/immersiveviewer-devcon2027">Code on GitHub</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://formasequence-devcon2027.pages.dev"><img src="docs/media/readme/related-formasequence.jpg" alt="Forma Sequence: Build Your Construction Sequence in Revit. Play It Back with APS." width="100%"></a><br><b><a href="https://formasequence-devcon2027.pages.dev">Forma Sequence: Build Your Construction Sequence in Revit. Play It Back with APS.</a></b><br><sub><a href="https://github.com/hmocoreinnovation/formasequence-devcon2027">Code on GitHub</a></sub></td>
<td width="50%"></td>
</tr>
</table>

<br>

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="src/assets/logo_core_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="src/assets/logo_core_light.png">
    <img alt="Grupo Hermosillo — Core Innovation" src="src/assets/logo_core_light.png" height="64">
  </picture>
  <br>
  <sub>QA/QC DevCon 2027 Demo Suite · Ecosistema Core Innovation (Grupo Hermosillo)</sub>
</div>
