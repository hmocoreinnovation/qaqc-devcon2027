"""Multimodal LLM integration (local Ollama VLM and Google Gemini API) for architectural revision analysis."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import ollama
from google import genai
from google.genai import types
from PIL import Image
from pydantic import BaseModel, Field

from src.differ import DiffCluster, DiffResult


class ClusterAnalysis(BaseModel):
    """Structured semantic analysis of a single architectural plan change cluster."""

    cluster_id: str = Field(description="Cluster identifier matching the input, e.g., cluster_01")
    title: str = Field(description="Concise architectural title of the modification")
    discipline_category: str = Field(
        description="Architectural category, e.g., Dimensioning, Partition/Wall Layout, Title Block / Revision Log, Plumbing/Fixtures, Annotation"
    )
    location_description: str = Field(
        description="Human-readable location on the sheet (room name, grid line, or title block section)"
    )
    change_type: str = Field(description="Addition, Deletion, Modification, or Revision Metadata")
    semantic_summary: str = Field(
        description="Detailed explanation of what changed between the BEFORE and AFTER views and its architectural meaning"
    )
    dimensional_or_text_delta: str = Field(
        description="Specific callout of added/removed dimensions, dates, revision numbers, or geometry shifts"
    )
    impact_severity: str = Field(description="Low, Medium, or High construction/coordination impact")


class RevisionAnalysis(BaseModel):
    """Single-cluster structured output schema used for per-cluster local Ollama VLM calls."""

    title: str = Field(description="Concise architectural title of the modification")
    discipline_category: str = Field(
        description="Architectural category, e.g., Dimensioning, Partition/Wall Layout, Title Block / Revision Log, Plumbing/Fixtures, Annotation"
    )
    location_description: str = Field(
        description="Human-readable location on the sheet (room name, grid line, or title block section)"
    )
    change_type: str = Field(description="Addition, Deletion, Modification, or Revision Metadata")
    semantic_summary: str = Field(
        description="Detailed explanation of what changed between the BEFORE and AFTER views and its architectural meaning"
    )
    dimensional_or_text_delta: str = Field(
        description="Specific callout of added/removed dimensions, dates, revision numbers, or geometry shifts"
    )
    impact_severity: str = Field(description="Low, Medium, or High construction/coordination impact")


class RevisionReportSchema(BaseModel):
    """Top-level structured report returned by the LLM analyzer."""

    executive_summary: str = Field(
        description="High-level summary of the architectural revision between Past Version and Last Version"
    )
    sheet_metadata_changes: str = Field(
        description="Summary of revision number, issue date, or milestone changes detected in the title block"
    )
    cluster_analyses: List[ClusterAnalysis] = Field(
        description="Detailed semantic analysis for each detected cluster"
    )


def has_valid_api_key() -> bool:
    """Return True if GEMINI_API_KEY is present in the environment and not a placeholder."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return False
    placeholders = {"your_gemini_api_key_here", "your_api_key_here", "changeme", "todo"}
    return key.lower() not in placeholders


def analyze_clusters_with_ollama(
    diff_result: DiffResult,
    model_name: Optional[str] = None,
) -> RevisionReportSchema:
    """
    Analyze detected change clusters 100% locally using Ollama (`ollama.chat()`) with
    structured JSON schema output (`format=RevisionAnalysis.model_json_schema()`),
    passing the `before` and `after` cropped PNG paths in the `images` list along with
    the extracted text/vector diff JSON.
    """
    resolved_model = (
        model_name
        or os.getenv("OLLAMA_MODEL", "qwen2.5vl:7b").strip()
        or "qwen2.5vl:7b"
    )

    cluster_analyses: List[ClusterAnalysis] = []

    for cluster in diff_result.clusters:
        cluster_diff_json = {
            "cluster_id": cluster.cluster_id,
            "region_hint": cluster.region_hint,
            "change_category": cluster.change_category,
            "bbox_visual_pts": cluster.bbox_visual,
            "removed_words": cluster.removed_words,
            "added_words": cluster.added_words,
            "removed_drawings_count": cluster.removed_drawings_count,
            "added_drawings_count": cluster.added_drawings_count,
            "context_text_before": cluster.context_text_before[:15],
            "context_text_after": cluster.context_text_after[:15],
        }

        prompt = (
            "You are a Senior Principal Architect and BIM/CAD Quality Control Reviewer.\n"
            "Compare the attached BEFORE (Past Version) and AFTER (Last Version) high-DPI architectural plan crops "
            "alongside the extracted PyMuPDF vector and text diff JSON below.\n\n"
            f"Extracted Cluster Diff JSON:\n```json\n{json.dumps(cluster_diff_json, indent=2)}\n```\n\n"
            "Return a structured JSON analysis identifying what changed geometrically and textually, "
            "its discipline category, location, dimensional/text delta, and impact severity."
        )

        image_paths: List[str] = []
        for p in (cluster.before_image_path, cluster.after_image_path):
            if p and Path(p).exists():
                image_paths.append(str(Path(p)))

        response = ollama.chat(
            model=resolved_model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                    "images": image_paths,
                }
            ],
            format=RevisionAnalysis.model_json_schema(),
            options={"temperature": 0.1},
        )

        msg_content = response["message"]["content"] if isinstance(response, dict) else response.message.content
        parsed = RevisionAnalysis.model_validate_json(msg_content)

        cluster_analyses.append(
            ClusterAnalysis(
                cluster_id=cluster.cluster_id,
                title=parsed.title,
                discipline_category=parsed.discipline_category,
                location_description=parsed.location_description,
                change_type=parsed.change_type,
                semantic_summary=parsed.semantic_summary,
                dimensional_or_text_delta=parsed.dimensional_or_text_delta,
                impact_severity=parsed.impact_severity,
            )
        )

    # Synthesize top-level executive summary and sheet metadata summary from cluster analyses
    title_block_notes = [
        f"{c.cluster_id} ({c.title}): {c.dimensional_or_text_delta}"
        for c in cluster_analyses
        if "title block" in c.location_description.lower()
        or "revision" in c.discipline_category.lower()
        or "rev" in c.title.lower()
    ]
    sheet_metadata_changes = (
        "; ".join(title_block_notes)
        if title_block_notes
        else "Analyzed locally via Ollama VLM across title block and drawing clusters."
    )
    executive_summary = (
        f"Local Ollama VLM (`{resolved_model}`) analyzed {len(cluster_analyses)} spatial change cluster(s) "
        f"between `{Path(diff_result.old_pdf).name}` and `{Path(diff_result.new_pdf).name}` "
        f"(-{diff_result.removed_drawings_count}/+{diff_result.added_drawings_count} vector paths, "
        f"-{diff_result.removed_words_count}/+{diff_result.added_words_count} words)."
    )

    return RevisionReportSchema(
        executive_summary=executive_summary,
        sheet_metadata_changes=sheet_metadata_changes,
        cluster_analyses=cluster_analyses,
    )


def analyze_clusters_with_gemini(
    diff_result: DiffResult,
    model_name: Optional[str] = None,
) -> RevisionReportSchema:
    """
    Send the high-DPI before/after/overlay crops and structured vector/text diff metadata
    to Gemini using `google-genai` and return a validated `RevisionReportSchema`.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or not has_valid_api_key():
        raise RuntimeError(
            "GEMINI_API_KEY is not configured or is still set to a placeholder. "
            "Set a valid GEMINI_API_KEY in your .env file."
        )

    resolved_model = model_name or os.getenv("GEMINI_MODEL", "gemini-4-argon").strip() or "gemini-4-argon"
    client = genai.Client(api_key=api_key)

    contents: List[Any] = [
        (
            "You are a Senior Principal Architect and BIM/CAD Quality Control Reviewer.\n"
            "You are comparing two revisions of a vector architectural PDF drawing:\n"
            f"- OLD / PAST VERSION: `{Path(diff_result.old_pdf).name}`\n"
            f"- NEW / LAST VERSION: `{Path(diff_result.new_pdf).name}`\n\n"
            "Our automated PyMuPDF vector/text differ has isolated all geometric path changes and text changes "
            f"into {len(diff_result.clusters)} spatial cluster(s).\n"
            "For each cluster below, you are given:\n"
            "1. Structured metadata (exact added/removed words, nearby context text, vector path counts, and sheet location hint).\n"
            "2. Three high-DPI (300 DPI) image crops: BEFORE (Old), AFTER (New), and DIFF OVERLAY (Red = removed ink, Green = added ink, Gray = unchanged).\n\n"
            "Analyze every cluster carefully and produce a complete, accurate architectural revision report."
        )
    ]

    for cluster in diff_result.clusters:
        cluster_prompt = (
            f"\n--- CLUSTER `{cluster.cluster_id}` ---\n"
            f"- Region Hint: {cluster.region_hint}\n"
            f"- Change Category: {cluster.change_category}\n"
            f"- Visual Bounding Box (pts): {cluster.bbox_visual}\n"
            f"- Removed Words: {json.dumps(cluster.removed_words)}\n"
            f"- Added Words: {json.dumps(cluster.added_words)}\n"
            f"- Vector Paths Removed: {cluster.removed_drawings_count} | Added: {cluster.added_drawings_count}\n"
            f"- Nearby Context Text (Before): {json.dumps(cluster.context_text_before[:15])}\n"
            f"- Nearby Context Text (After): {json.dumps(cluster.context_text_after[:15])}\n"
            "Attached images in order: [1] BEFORE (Past Version), [2] AFTER (Last Version), [3] DIFF OVERLAY (Red=Removed, Green=Added)."
        )
        contents.append(cluster_prompt)

        for img_path in (cluster.before_image_path, cluster.after_image_path, cluster.overlay_image_path):
            if img_path and Path(img_path).exists():
                img = Image.open(img_path)
                img.load()
                contents.append(img)

    candidate_models = [resolved_model]
    for fallback in ("gemini-4-argon", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    last_err: Optional[Exception] = None
    response = None
    for candidate in candidate_models:
        try:
            response = client.models.generate_content(
                model=candidate,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=RevisionReportSchema,
                    temperature=0.1,
                ),
            )
            break
        except Exception as err:
            last_err = err
            print(f"  [Gemini] Model '{candidate}' unavailable ({type(err).__name__}), trying next fallback...")

    if response is None and last_err is not None:
        raise last_err

    if response.parsed is not None and isinstance(response.parsed, RevisionReportSchema):
        return response.parsed

    raw_text = response.text or "{}"
    return RevisionReportSchema.model_validate_json(raw_text)


def write_revision_reports(
    diff_result: DiffResult,
    overview_image_path: str,
    output_dir: str | Path,
    llm_report: Optional[RevisionReportSchema] = None,
    provider: str = "ollama",
) -> Tuple[Path, Path]:
    """
    Write `output/revision_report.json` and `output/revision_report.md`.
    Works with local Ollama VLM, Google Gemini API, and `--dry-run` mode.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    json_report_path = out_path / "revision_report.json"
    md_report_path = out_path / "revision_report.md"

    analysis_by_id: Dict[str, ClusterAnalysis] = {}
    if llm_report is not None:
        for item in llm_report.cluster_analyses:
            analysis_by_id[item.cluster_id] = item

    mode_label = f"{provider}_multimodal" if llm_report is not None else "dry_run_vector_only"
    combined_payload: Dict[str, Any] = {
        "mode": mode_label,
        "provider": provider if llm_report is not None else "none",
        "overview_image_path": overview_image_path,
        "diff_summary": diff_result.to_dict()["summary"],
        "old_pdf": diff_result.old_pdf,
        "new_pdf": diff_result.new_pdf,
        "executive_summary": (
            llm_report.executive_summary
            if llm_report
            else "Dry-run vector & text diff completed locally without calling an LLM/VLM backend."
        ),
        "sheet_metadata_changes": (
            llm_report.sheet_metadata_changes
            if llm_report
            else "Run with a running local Ollama instance (`--provider ollama`) or Gemini API key (`--provider gemini`) for AI semantic interpretation."
        ),
        "clusters": [],
    }

    for c in diff_result.clusters:
        c_dict = c.to_dict()
        if c.cluster_id in analysis_by_id:
            c_dict["ai_analysis"] = analysis_by_id[c.cluster_id].model_dump()
        else:
            c_dict["ai_analysis"] = None
        combined_payload["clusters"].append(c_dict)

    json_report_path.write_text(json.dumps(combined_payload, indent=2), encoding="utf-8")

    # Build Markdown report
    analysis_desc = (
        f"Full Multimodal Analysis ({provider.upper()})"
        if llm_report
        else "Dry-Run (Vector & Text Extraction + High-DPI Cropping)"
    )
    lines: List[str] = [
        "# Architectural Plan Revision Report",
        "",
        f"- **Past Version (Old)**: `{diff_result.old_pdf}` (Page {diff_result.old_page + 1})",
        f"- **Last Version (New)**: `{diff_result.new_pdf}` (Page {diff_result.new_page + 1})",
        f"- **Sheet Size**: {diff_result.page_width_pts} x {diff_result.page_height_pts} pts (Rotation: {diff_result.rotation}°)",
        f"- **Analysis Mode**: `{analysis_desc}`",
        "",
        "## 1. Executive Summary",
        "",
        combined_payload["executive_summary"],
        "",
        "### Sheet Metadata & Title Block Delta",
        "",
        combined_payload["sheet_metadata_changes"],
        "",
        "## 2. Quantitative Vector & Text Diff Summary",
        "",
        "| Metric | Past Version | Last Version | Removed (-) | Added (+) |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| **Vector Paths (Drawings)** | {diff_result.total_old_drawings:,} | {diff_result.total_new_drawings:,} | -{diff_result.removed_drawings_count:,} | +{diff_result.added_drawings_count:,} |",
        f"| **Selectable Words** | {diff_result.total_old_words:,} | {diff_result.total_new_words:,} | -{diff_result.removed_words_count:,} | +{diff_result.added_words_count:,} |",
        f"| **Spatial Change Clusters** | — | — | — | **{len(diff_result.clusters)}** |",
        "",
        "### Sheet Overview Diff Map",
        "",
        "![Overview Diff Map](crops/overview_diff_map.png)",
        "",
        "## 3. Detected Change Clusters",
        "",
    ]

    for c in diff_result.clusters:
        ai = analysis_by_id.get(c.cluster_id)
        title = ai.title if ai else f"{c.region_hint} ({c.change_category})"
        lines.append(f"### `{c.cluster_id.upper()}` — {title}")
        lines.append("")
        if ai:
            lines.append(f"- **Discipline / Category**: {ai.discipline_category}")
            lines.append(f"- **Location**: {ai.location_description} (`{c.bbox_visual}`)")
            lines.append(f"- **Change Type**: {ai.change_type} | **Impact Severity**: {ai.impact_severity}")
            lines.append(f"- **Dimensional / Text Delta**: {ai.dimensional_or_text_delta}")
            lines.append("")
            lines.append(f"**Semantic Summary**: {ai.semantic_summary}")
            lines.append("")
        else:
            lines.append(f"- **Region Hint**: {c.region_hint}")
            lines.append(f"- **Change Category**: `{c.change_category}`")
            lines.append(f"- **Visual Coordinates (pts)**: `{c.bbox_visual}`")
            lines.append("")

        lines.append("#### Extracted Vector & Text Evidence")
        lines.append(f"- **Removed Words ({len(c.removed_words)})**: `{', '.join(c.removed_words) if c.removed_words else 'None'}`")
        lines.append(f"- **Added Words ({len(c.added_words)})**: `{', '.join(c.added_words) if c.added_words else 'None'}`")
        lines.append(f"- **Vector Drawings Delta**: `-{c.removed_drawings_count}` removed / `+{c.added_drawings_count}` added")
        lines.append("")
        lines.append("#### High-DPI Visual Crops (300 DPI)")
        lines.append("")
        lines.append("| Past Version (Before) | Last Version (After) | Visual Diff Overlay (Red=Removed, Green=Added) |")
        lines.append("| :---: | :---: | :---: |")
        lines.append(
            f"| ![Before](crops/{c.cluster_id}_before.png) | ![After](crops/{c.cluster_id}_after.png) | ![Overlay](crops/{c.cluster_id}_diff_overlay.png) |"
        )
        lines.append("")

    md_report_path.write_text("\n".join(lines), encoding="utf-8")
    return json_report_path, md_report_path
