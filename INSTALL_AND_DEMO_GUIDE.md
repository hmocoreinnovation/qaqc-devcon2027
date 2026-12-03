# Installation & Execution Guide — AI Plan Scan Demo (`qaqc-devcon2027`)

This guide walks you step-by-step through installing **AI Plan Scan**, testing it with the built-in synthetic blueprints, comparing your own architectural PDF revisions via the **Drag-and-Drop Web Studio** or **CLI**, and optionally connecting a local or cloud Vision-Language Model.

---

## 1. Prerequisites

- **Python 3.10, 3.11, or 3.12** ([python.org/downloads](https://www.python.org/downloads/))
- **Git** ([git-scm.com](https://git-scm.com/))
- A modern web browser (Chrome, Edge, Firefox, or Safari)

*(No GPU, API key, or external database is required to run the core Vector Diff & Interactive Visual Comparator!)*

---

## 2. Step-by-Step Installation

### Windows (PowerShell)
```powershell
# 1. Clone the repository
git clone https://github.com/hmocoreinnovation/qaqc-devcon2027.git
cd qaqc-devcon2027

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install Python dependencies
pip install -r requirements.txt
```

### macOS / Linux (Terminal)
```bash
# 1. Clone the repository
git clone https://github.com/hmocoreinnovation/qaqc-devcon2027.git
cd qaqc-devcon2027

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install Python dependencies
pip install -r requirements.txt
```

---

## 3. Running the Interactive Drag-and-Drop Demo (`app.py`)

The easiest way to experience AI Plan Scan is through the built-in **Web Studio**:

```bash
python app.py
```

1. Your default browser will open **`http://127.0.0.1:8080`**.
2. **Option A — Instant 1-Click Demo**:
   - Click **`⚡ Try 1-Click Sample Demo (Rev A vs Rev B)`** in the top-right corner of the card.
   - Within ~2 seconds, the Interactive Blueprint Comparator will load below, highlighting the 4 architectural changes between `DevCon2027_Lab_Plan_RevA.pdf` and `DevCon2027_Lab_Plan_RevB.pdf` (shifted AI Server Room partition, updated dimensions, new egress door `D-104B`, and Title Block Revision `B`).
3. **Option B — Upload Your Own Two PDFs**:
   - Drag & drop your **Baseline / Past Version (`.pdf`)** into **Step 1**.
   - Drag & drop your **Current / Revised Version (`.pdf`)** into **Step 2**.
   - *(Optional)* If your PDF has multiple pages, select the **Page #** for each file.
   - Choose your **Analysis Mode** (`Vector & Visual Diff Only`, `Local Vision AI via Ollama`, or `Google Gemini Multimodal AI`).
   - Click **`Compare Architectural Plans →`**.

### Using the Interactive Blueprint Comparator
Once your scan finishes, explore the interactive dashboard:
- **⇔ Swipe Slider**: Drag the `Swipe Split` slider left and right to wipe between the Past and Current drawings.
- **◈ Red / Green Diff Overlay**: Click to view exact pixel/vector additions in **Green** and deletions in **Red**.
- **◐ Onion-Skin Opacity Blend**: Overlay both versions with adjustable transparency.
- **Drill into 300 DPI Clusters**: Click any **orange cluster box** directly on the full blueprint—or select any pill tab (`CLUSTER 01`, `CLUSTER 02`, …)—to inspect high-resolution 300 DPI crops alongside extracted word tokens.
- **Zoom & Pan**: Use your **mouse scroll wheel** inside the blueprint viewport to zoom (`50%`–`500%`) and **click-and-drag** to pan.
- **Share Standalone Report**: Click **`⬇ Download Standalone HTML`** to save a single self-contained `.html` file (with all images embedded) that anyone on your team can open offline in any browser.

---

## 4. Optional: Enabling AI Architectural Commentary

All vector extraction, spatial clustering, and visual overlays work **100% locally without AI**. If you also want automated natural-language architectural commentary explaining each cluster:

### Option A: 100% Local & Private via Ollama (Recommended for NDA Plans)
1. Install Ollama from [ollama.com](https://ollama.com).
2. Pull a vision-language model:
   ```bash
   ollama pull qwen2.5vl:7b
   ```
3. Ensure Ollama is running (`ollama serve`), then select **`Local Vision AI via Ollama`** in `python app.py` or run:
   ```bash
   python -m src.main --old-pdf "Plan_v1.pdf" --new-pdf "Plan_v2.pdf" --provider ollama --open-viewer
   ```

### Option B: Cloud Multimodal AI via Google Gemini
1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Edit `.env` and set your API key:
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_actual_gemini_api_key
   GEMINI_MODEL=gemini-2.5-flash
   ```
   *(Alternatively, paste your key directly into the temporary password box in `python app.py`, which keeps it in memory only for that session).*
3. Run:
   ```bash
   python -m src.main --old-pdf "Plan_v1.pdf" --new-pdf "Plan_v2.pdf" --provider gemini --open-viewer
   ```

---

## 5. Regenerating the Synthetic Demo Blueprints

If you ever want to customize or regenerate the NDA-free sample blueprints in `samples/`:

```bash
python generate_sample_pdfs.py
```

---

## 6. Troubleshooting

| Issue | Solution |
| :--- | :--- |
| **`One or both PDF pages contain no selectable vector paths or text`** | Make sure your PDFs were exported directly from CAD/BIM software (Revit, AutoCAD, Archicad) as vector PDFs rather than scanned paper images. |
| **Port `8080` is already in use** | Run `python app.py --port 8090` to bind to an alternative port. |
| **PowerShell blocks `.venv\Scripts\Activate.ps1`** | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in PowerShell first, then re-run `.\.venv\Scripts\Activate.ps1`. |
| **Ollama warning (`ConnectionError`)** | Start the local Ollama app or run `ollama serve` in another terminal, or use `Vector & Visual Diff Only` (`--dry-run`) mode. |
