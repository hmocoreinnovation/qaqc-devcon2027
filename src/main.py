"""CLI entry point orchestrating the Vector PDF Architectural Plan Diff pipeline."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Tuple

from dotenv import load_dotenv

from src.pipeline import run_plan_scan


def discover_default_pdfs() -> Tuple[Path, Path, int, int]:
    """
    Auto-discover input PDFs when `--old-pdf` and `--new-pdf` are omitted:
    1. Checks `PDF Ref/` if the user created a local reference folder.
    2. Falls back to the built-in synthetic NDA-free `samples/` plans so the demo works out-of-the-box.
    """
    pdf_ref_dir = Path("PDF Ref")
    if pdf_ref_dir.exists():
        past_dir = pdf_ref_dir / "Past Version"
        last_dir = pdf_ref_dir / "Last Version"
        if past_dir.exists() and last_dir.exists():
            past_pdfs = sorted(past_dir.glob("*.pdf"))
            last_pdfs = sorted(last_dir.glob("*.pdf"))
            if past_pdfs and last_pdfs:
                return past_pdfs[0], last_pdfs[0], 0, 0

        all_pdfs = sorted(pdf_ref_dir.rglob("*.pdf"))
        if len(all_pdfs) >= 2:
            return all_pdfs[0], all_pdfs[1], 0, 0
        if len(all_pdfs) == 1:
            return all_pdfs[0], all_pdfs[0], 0, 1

    samples_dir = Path("samples")
    sample_a = samples_dir / "DevCon2027_Lab_Plan_RevA.pdf"
    sample_b = samples_dir / "DevCon2027_Lab_Plan_RevB.pdf"
    if sample_a.exists() and sample_b.exists():
        return sample_a, sample_b, 0, 0

    raise FileNotFoundError(
        "No input PDFs specified. Pass `--old-pdf <v1.pdf> --new-pdf <v2.pdf>`, "
        "or run `python generate_sample_pdfs.py` to generate the synthetic demo plans."
    )


def parse_args() -> argparse.Namespace:
    default_provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
    if default_provider not in ("ollama", "gemini"):
        default_provider = "ollama"

    parser = argparse.ArgumentParser(
        description="AI Plan Scan — Vector PDF Architectural Plan Revision Comparator"
    )
    parser.add_argument(
        "--old-pdf",
        type=str,
        default=None,
        help="Path to the older/baseline version PDF (defaults to built-in synthetic sample Rev A)",
    )
    parser.add_argument(
        "--new-pdf",
        type=str,
        default=None,
        help="Path to the newer/revised version PDF (defaults to built-in synthetic sample Rev B)",
    )
    parser.add_argument(
        "--old-page",
        type=int,
        default=None,
        help="0-based page index in the old PDF (default: 0)",
    )
    parser.add_argument(
        "--new-page",
        type=int,
        default=None,
        help="0-based page index in the new PDF (default: 0)",
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["gemini", "ollama"],
        default=default_provider,
        help="Optional VLM backend for semantic commentary: 'ollama' (100%% local, default) or 'gemini'",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Optional model name override for Ollama or Gemini",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="output",
        help="Directory to write crops, reports, and interactive HTML viewer (default: output)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Rendering DPI for cluster crops (default: 300)",
    )
    parser.add_argument(
        "--cluster-distance",
        type=float,
        default=40.0,
        help="Spatial clustering threshold in PDF points (default: 40.0)",
    )
    parser.add_argument(
        "--crop-padding",
        type=float,
        default=60.0,
        help="Context padding around each cluster bounding box in PDF points (default: 60.0)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run 100%% deterministic vector/text diff and interactive HTML viewer generation without calling an AI model",
    )
    parser.add_argument(
        "--open-viewer",
        action="store_true",
        help="Automatically open output/interactive_viewer.html in the default web browser",
    )
    return parser.parse_args()


def main() -> int:
    load_dotenv()
    args = parse_args()

    if args.old_pdf and args.new_pdf:
        old_pdf = Path(args.old_pdf)
        new_pdf = Path(args.new_pdf)
        old_page = args.old_page if args.old_page is not None else 0
        new_page = args.new_page if args.new_page is not None else 0
    else:
        old_pdf, new_pdf, def_old_p, def_new_p = discover_default_pdfs()
        old_page = args.old_page if args.old_page is not None else def_old_p
        new_page = args.new_page if args.new_page is not None else def_new_p

    print("=== AI Plan Scan — Vector PDF Revision Comparator ===")
    print(f"Baseline PDF : {old_pdf} (page {old_page})")
    print(f"Revised PDF  : {new_pdf} (page {new_page})")
    print(f"Mode         : {'VECTOR-ONLY (DRY-RUN)' if args.dry_run else args.provider.upper()}")

    try:
        artifacts = run_plan_scan(
            old_pdf=old_pdf,
            new_pdf=new_pdf,
            output_dir=args.output_dir,
            old_page=old_page,
            new_page=new_page,
            dpi=args.dpi,
            cluster_distance=args.cluster_distance,
            crop_padding=args.crop_padding,
            provider=args.provider,
            model_name=args.model,
            dry_run=args.dry_run,
            open_viewer=args.open_viewer,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    dr = artifacts.diff_result
    print(f"\nDetected {len(dr.clusters)} spatial change cluster(s):")
    print(f"  Vector Paths Delta : -{dr.removed_drawings_count} removed / +{dr.added_drawings_count} added")
    print(f"  Selectable Words Δ : -{dr.removed_words_count} removed / +{dr.added_words_count} added")
    if artifacts.ai_warning:
        print(f"\nNote: {artifacts.ai_warning}")

    print(
        f"\nSuccess! Generated artifacts:\n"
        f"  - Interactive HTML Viewer : {artifacts.html_viewer_path}\n"
        f"  - Markdown Report         : {artifacts.markdown_report_path}\n"
        f"  - Structured JSON Report  : {artifacts.json_report_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
