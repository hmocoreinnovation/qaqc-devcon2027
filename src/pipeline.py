"""Reusable programmatic pipeline for AI Plan Scan (CLI, Web App, and external tool integration)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from src.analyzer import (
    RevisionReportSchema,
    analyze_clusters_with_gemini,
    analyze_clusters_with_ollama,
    has_valid_api_key,
    write_revision_reports,
)
from src.differ import DiffResult, compute_page_diff
from src.extractor import extract_page_elements
from src.renderer import render_cluster_crops
from src.viewer import generate_interactive_html_viewer


@dataclass
class ScanArtifacts:
    """Paths and structured results produced by a single Plan Scan execution."""

    diff_result: DiffResult
    html_viewer_path: Path
    markdown_report_path: Path
    json_report_path: Path
    diff_metadata_path: Path
    overview_image_path: str
    ai_used: bool
    ai_warning: Optional[str] = None


def run_plan_scan(
    old_pdf: str | Path,
    new_pdf: str | Path,
    output_dir: str | Path = "output",
    old_page: int = 0,
    new_page: int = 0,
    dpi: int = 300,
    cluster_distance: float = 40.0,
    crop_padding: float = 60.0,
    provider: str = "ollama",
    model_name: Optional[str] = None,
    dry_run: bool = False,
    gemini_api_key_override: Optional[str] = None,
    open_viewer: bool = False,
) -> ScanArtifacts:
    """
    Execute the complete Vector PDF Architectural Plan Diff pipeline:
    1. Extract vector paths and selectable words via PyMuPDF.
    2. Filter unchanged primitives and group changes into spatial clusters.
    3. Render high-DPI before/after/overlay PNG crops and full-sheet layers.
    4. Optionally run local Ollama VLM or Google Gemini API semantic analysis.
    5. Generate the standalone Interactive HTML Blueprint Comparator, Markdown, and JSON reports.
    """
    old_pdf_path = Path(old_pdf)
    new_pdf_path = Path(new_pdf)
    out_dir = Path(output_dir)
    crops_dir = out_dir / "crops"
    out_dir.mkdir(parents=True, exist_ok=True)
    crops_dir.mkdir(parents=True, exist_ok=True)

    old_ext = extract_page_elements(old_pdf_path, old_page)
    new_ext = extract_page_elements(new_pdf_path, new_page)

    if not old_ext.is_vector_pdf or not new_ext.is_vector_pdf:
        raise ValueError(
            "One or both PDF pages contain no selectable vector paths or text. "
            "Ensure you are uploading CAD/BIM-exported vector PDFs rather than flat raster scans."
        )

    diff_result = compute_page_diff(
        old_ext=old_ext,
        new_ext=new_ext,
        cluster_distance=cluster_distance,
        crop_padding=crop_padding,
    )

    overview_path, _ = render_cluster_crops(diff_result, crops_dir=crops_dir, dpi=dpi)

    diff_meta_path = out_dir / "diff_metadata.json"
    diff_meta_path.write_text(json.dumps(diff_result.to_dict(), indent=2), encoding="utf-8")

    llm_report: Optional[RevisionReportSchema] = None
    ai_warning: Optional[str] = None
    provider_label = "vector-only" if dry_run else provider.lower()

    if not dry_run and len(diff_result.clusters) > 0:
        if provider.lower() == "ollama":
            resolved_ollama = model_name or os.getenv("OLLAMA_MODEL", "qwen2.5vl:7b").strip() or "qwen2.5vl:7b"
            try:
                llm_report = analyze_clusters_with_ollama(diff_result, model_name=resolved_ollama)
            except Exception as exc:
                ai_warning = (
                    f"Local Ollama VLM unavailable ({type(exc).__name__}). "
                    f"Start Ollama (`ollama serve`) and pull `{resolved_ollama}` for AI commentary. "
                    "Showing 100% deterministic vector & visual diff results."
                )
        elif provider.lower() == "gemini":
            prev_key = os.environ.get("GEMINI_API_KEY")
            if gemini_api_key_override and gemini_api_key_override.strip():
                os.environ["GEMINI_API_KEY"] = gemini_api_key_override.strip()
            try:
                if not has_valid_api_key():
                    ai_warning = (
                        "GEMINI_API_KEY is not set. Add it in .env or the Web UI field for Gemini commentary. "
                        "Showing 100% deterministic vector & visual diff results."
                    )
                else:
                    llm_report = analyze_clusters_with_gemini(diff_result, model_name=model_name)
            except Exception as exc:
                ai_warning = f"Gemini API call skipped ({type(exc).__name__}: {exc}). Showing deterministic vector diff results."
            finally:
                if gemini_api_key_override and gemini_api_key_override.strip():
                    if prev_key is None:
                        os.environ.pop("GEMINI_API_KEY", None)
                    else:
                        os.environ["GEMINI_API_KEY"] = prev_key

    json_report, md_report = write_revision_reports(
        diff_result=diff_result,
        overview_image_path=overview_path,
        output_dir=out_dir,
        llm_report=llm_report,
        provider=provider_label,
    )

    html_viewer = generate_interactive_html_viewer(
        diff_result=diff_result,
        output_dir=out_dir,
        llm_report=llm_report,
        provider=provider_label if llm_report is not None else "vector-only",
        open_in_browser=open_viewer,
    )

    return ScanArtifacts(
        diff_result=diff_result,
        html_viewer_path=html_viewer,
        markdown_report_path=md_report,
        json_report_path=json_report,
        diff_metadata_path=diff_meta_path,
        overview_image_path=overview_path,
        ai_used=llm_report is not None,
        ai_warning=ai_warning,
    )
