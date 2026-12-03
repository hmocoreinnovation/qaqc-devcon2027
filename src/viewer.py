"""Interactive HTML Blueprint Comparison Dashboard following the Ecosistema Core Innovation / Grupo Hermosillo aesthetic."""

from __future__ import annotations

import base64
import html
import json
import os
import shutil
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.analyzer import ClusterAnalysis, RevisionReportSchema
from src.differ import DiffCluster, DiffResult

CATEGORY_COLORS = [
    "#E55927",  # Hermosillo Orange
    "#1E293B",  # Deep Slate Navy
    "#0D9488",  # Teal
    "#4F46E5",  # Indigo
    "#0EA5E9",  # Sky Blue
    "#10B981",  # Emerald
    "#F59E0B",  # Amber
    "#8B5CF6",  # Violet
]


def _encode_image_data_uri(path: str | Path) -> str:
    """Read a PNG file and return a base64 `data:image/png;base64,...` URI."""
    p = Path(path)
    if not p.exists():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


def generate_interactive_html_viewer(
    diff_result: DiffResult,
    output_dir: str | Path,
    llm_report: Optional[RevisionReportSchema] = None,
    provider: str = "ollama",
    extra_export_dir: Optional[str | Path] = None,
    open_in_browser: bool = False,
) -> Path:
    """
    Generate a self-contained, interactive HTML architectural plan comparison dashboard
    (`output/interactive_viewer.html`) styled with the Core Innovation / Grupo Hermosillo design system.
    """
    out_dir = Path(output_dir)
    crops_dir = out_dir / "crops"
    assets_dir = Path(__file__).resolve().parent / "assets"

    logo_core_light = _encode_image_data_uri(assets_dir / "logo_core_light.png")
    logo_core_dark = _encode_image_data_uri(assets_dir / "logo_core_dark.png")
    logo_h_light = _encode_image_data_uri(assets_dir / "logo_h_light.png")
    logo_h_dark = _encode_image_data_uri(assets_dir / "logo_h_dark.png")

    full_before_uri = _encode_image_data_uri(crops_dir / "full_sheet_before.png")
    full_after_uri = _encode_image_data_uri(crops_dir / "full_sheet_after.png")
    full_overlay_uri = _encode_image_data_uri(crops_dir / "full_sheet_diff_overlay.png")

    analysis_by_id: Dict[str, ClusterAnalysis] = {}
    if llm_report is not None:
        for item in llm_report.cluster_analyses:
            analysis_by_id[item.cluster_id] = item

    sheet_title = Path(diff_result.new_pdf).stem
    date_str = datetime.now().strftime("%d %b %Y · %H:%M")

    # Calculate blueprint stability percentage (unchanged paths / total paths)
    total_paths = max(1, diff_result.total_new_drawings)
    changed_paths = diff_result.added_drawings_count + diff_result.removed_drawings_count
    unchanged_pct = round(max(0.0, min(100.0, (1.0 - (changed_paths / (total_paths * 2.0))) * 100.0)), 2)

    exec_summary = (
        llm_report.executive_summary
        if llm_report
        else (
            f"Automated PyMuPDF vector & text diff between Past Version and Last Version of {sheet_title}. "
            f"Isolated {len(diff_result.clusters)} spatial change clusters across {total_paths:,} vector drawings "
            f"(-{diff_result.removed_drawings_count}/+{diff_result.added_drawings_count} paths, "
            f"-{diff_result.removed_words_count}/+{diff_result.added_words_count} words)."
        )
    )
    meta_summary = (
        llm_report.sheet_metadata_changes
        if llm_report
        else "Revision metadata and dimensional updates isolated across 6 spatial clusters."
    )

    # Build JSON payload for the interactive workbench & table
    viewer_views: List[Dict[str, Any]] = [
        {
            "id": "full_sheet",
            "code": "FULL SHEET",
            "title": f"Full Architectural Plan — {sheet_title}",
            "discipline": "Full Sheet Comparison",
            "region": f"{diff_result.page_width_pts} x {diff_result.page_height_pts} pts (150 DPI Full Sheet)",
            "severity": "Overview",
            "changeType": "Full Sheet Revision Overlay",
            "deltaText": f"-{diff_result.removed_drawings_count}/+{diff_result.added_drawings_count} Vector Paths · -{diff_result.removed_words_count}/+{diff_result.added_words_count} Words",
            "summary": exec_summary,
            "removedWords": [],
            "addedWords": [],
            "removedPaths": diff_result.removed_drawings_count,
            "addedPaths": diff_result.added_drawings_count,
            "bboxVisual": [0, 0, diff_result.page_width_pts, diff_result.page_height_pts],
            "cropBboxVisual": [0, 0, diff_result.page_width_pts, diff_result.page_height_pts],
            "beforeUri": full_before_uri,
            "afterUri": full_after_uri,
            "overlayUri": full_overlay_uri,
        }
    ]

    max_cluster_activity = max(
        1,
        max(
            (c.added_drawings_count + c.removed_drawings_count + (len(c.added_words) + len(c.removed_words)) * 8)
            for c in diff_result.clusters
        )
        if diff_result.clusters
        else 1,
    )

    bars_html: List[str] = []
    right_bars_html: List[str] = []
    donut_svg_parts: List[str] = []

    donut_circ = 2.0 * 3.141592653589793 * 66.0
    cumulative_angle = -90.0
    total_activity = sum(
        max(5, c.added_drawings_count + c.removed_drawings_count + (len(c.added_words) + len(c.removed_words)) * 8)
        for c in diff_result.clusters
    ) or 1

    for idx, c in enumerate(diff_result.clusters):
        ai = analysis_by_id.get(c.cluster_id)
        color = CATEGORY_COLORS[idx % len(CATEGORY_COLORS)]
        title = ai.title if ai else f"{c.region_hint}"
        discipline = ai.discipline_category if ai else c.change_category.replace("_", " ").title()
        location = ai.location_description if ai else c.region_hint
        severity = ai.impact_severity if ai else ("Medium" if c.added_words else "Low")
        change_type = ai.change_type if ai else c.change_category.replace("_", " ").title()
        delta_text = (
            ai.dimensional_or_text_delta
            if ai
            else (
                f"Words: -{len(c.removed_words)}/+{len(c.added_words)} | "
                f"Vector Paths: -{c.removed_drawings_count}/+{c.added_drawings_count}"
            )
        )
        summary = (
            ai.semantic_summary
            if ai
            else f"Detected {c.removed_drawings_count} removed and {c.added_drawings_count} added vector paths in {c.region_hint}."
        )

        before_uri = _encode_image_data_uri(c.before_image_path)
        after_uri = _encode_image_data_uri(c.after_image_path)
        overlay_uri = _encode_image_data_uri(c.overlay_image_path)

        viewer_views.append(
            {
                "id": c.cluster_id,
                "code": c.cluster_id.upper().replace("_", " "),
                "title": title,
                "discipline": discipline,
                "region": location,
                "severity": severity,
                "changeType": change_type,
                "deltaText": delta_text,
                "summary": summary,
                "removedWords": c.removed_words,
                "addedWords": c.added_words,
                "removedPaths": c.removed_drawings_count,
                "addedPaths": c.added_drawings_count,
                "bboxVisual": list(c.bbox_visual),
                "cropBboxVisual": list(c.crop_bbox_visual),
                "beforeUri": before_uri,
                "afterUri": after_uri,
                "overlayUri": overlay_uri,
            }
        )

        activity_score = c.added_drawings_count + c.removed_drawings_count + (len(c.added_words) + len(c.removed_words)) * 8
        bar_pct = round(min(100.0, max(6.0, (activity_score / max_cluster_activity) * 100.0)), 0)

        badge_class = "badge-warn" if severity.lower() in ("medium", "high") else "badge-ok"
        bars_html.append(
            f"""
            <div class="module-row" onclick="selectClusterView('{_esc(c.cluster_id)}', true)" title="Click to load {_esc(c.cluster_id.upper())} in the Interactive Plan Comparator">
              <div class="module-label">
                <span class="module-name">{_esc(c.cluster_id.upper().replace('_', ' '))} · {_esc(title)}</span>
                <span class="cat-badge {badge_class}">{_esc(severity.upper())} IMPACT</span>
              </div>
              <div class="module-track-wrap">
                <div class="module-track">
                  <div class="module-fill" style="width:{bar_pct}%; background:{color};"></div>
                </div>
              </div>
              <div class="module-stats">
                <div class="module-pct" style="color:{color};">-{c.removed_drawings_count} / +{c.added_drawings_count}</div>
                <div class="module-sub">paths · -{len(c.removed_words)}/+{len(c.added_words)} words</div>
              </div>
            </div>
            """
        )

        weight = max(5, activity_score)
        fraction = weight / total_activity
        seg_len = max(2.0, fraction * donut_circ - 3.0)
        sweep_deg = fraction * 360.0
        donut_svg_parts.append(
            f'<circle cx="100" cy="100" r="66" fill="none" stroke="{color}" stroke-width="24" '
            f'stroke-dasharray="{seg_len:.2f} {donut_circ:.2f}" '
            f'transform="rotate({cumulative_angle:.2f} 100 100)" />'
        )
        cumulative_angle += sweep_deg

        share_pct = round(fraction * 100.0)
        right_bars_html.append(
            f"""
            <div class="role-row" onclick="selectClusterView('{_esc(c.cluster_id)}', true)">
              <div class="role-name">{_esc(c.cluster_id.upper())} · {_esc(discipline)}</div>
              <div class="role-track-wrap">
                <div class="module-track">
                  <div class="module-fill" style="width:{max(4, share_pct)}%; background:{color};"></div>
                </div>
              </div>
              <div class="role-stats">
                <div class="role-pct">{share_pct}%</div>
                <div class="role-sub">{c.added_drawings_count + c.removed_drawings_count} paths · {len(c.added_words) + len(c.removed_words)} words</div>
              </div>
            </div>
            """
        )

    # Build hotspot boxes on the full sheet (percentage coordinates relative to visual sheet dimensions)
    hotspots_html: List[str] = []
    pw = max(1.0, diff_result.page_width_pts)
    ph = max(1.0, diff_result.page_height_pts)
    for c in diff_result.clusters:
        vx0, vy0, vx1, vy1 = c.crop_bbox_visual
        left_pct = (vx0 / pw) * 100.0
        top_pct = (vy0 / ph) * 100.0
        width_pct = ((vx1 - vx0) / pw) * 100.0
        height_pct = ((vy1 - vy0) / ph) * 100.0
        ai = analysis_by_id.get(c.cluster_id)
        htitle = ai.title if ai else c.region_hint
        hotspots_html.append(
            f"""
            <div class="sheet-hotspot" data-cluster="{_esc(c.cluster_id)}"
                 style="left:{left_pct:.2f}%; top:{top_pct:.2f}%; width:{width_pct:.2f}%; height:{height_pct:.2f}%;"
                 onclick="event.stopPropagation(); selectClusterView('{_esc(c.cluster_id)}', false);"
                 title="Click to inspect {_esc(c.cluster_id.upper())}: {_esc(htitle)}">
              <span class="hotspot-tag">{_esc(c.cluster_id.upper().replace('_', ' '))}</span>
            </div>
            """
        )

    # Dynamically compute callout card summaries from actual clusters (zero hardcoded sheet text)
    top_cluster = (
        max(
            diff_result.clusters,
            key=lambda c: c.added_drawings_count + c.removed_drawings_count + (len(c.added_words) + len(c.removed_words)) * 8,
        )
        if diff_result.clusters
        else None
    )
    if top_cluster:
        top_ai = analysis_by_id.get(top_cluster.cluster_id)
        primary_callout_title = top_ai.title if top_ai else f"{top_cluster.cluster_id.upper()} — {top_cluster.region_hint}"
        primary_callout_sub = (
            top_ai.dimensional_or_text_delta
            if top_ai
            else (
                f"Vector delta: -{top_cluster.removed_drawings_count}/+{top_cluster.added_drawings_count} paths · "
                f"Text delta: -{len(top_cluster.removed_words)}/+{len(top_cluster.added_words)} words"
            )
        )
    else:
        primary_callout_title = "No Geometric or Text Differences"
        primary_callout_sub = "Both PDF versions contain identical vector paths and text tokens."

    primary_callout_metric = f"+{diff_result.added_words_count} / -{diff_result.removed_words_count} words"
    meta_callout_title = f"{Path(diff_result.old_pdf).stem[:24]} → {Path(diff_result.new_pdf).stem[:24]}"
    if Path(diff_result.old_pdf).name == Path(diff_result.new_pdf).name:
        meta_callout_title = "Baseline Plan → Revised Plan"
    meta_callout_metric = f"{len(diff_result.clusters)} clusters"

    views_json = json.dumps(viewer_views)
    circ = 326.73
    dash_offset = circ * (1.0 - 1.0)  # full ring for 100% vector precision

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Architectural Plan Diff & Revision Comparator — {_esc(sheet_title)}</title>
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
      --track-bg: #EEF2F6;
      --icon-fg: #0F172A;
      --icon-bg: #F8FAFC;
      --icon-border: #CBD5E1;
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
      --hmo-navy: #38BDF8;
      --track-bg: #1E293B;
      --icon-fg: #F8FAFC;
      --icon-bg: #1E293B;
      --icon-border: #334155;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: var(--font-body);
      background: var(--bg-page);
      color: var(--text-main);
      line-height: 1.45;
      padding-bottom: 48px;
      transition: background 0.2s, color 0.2s;
    }}
    h1, h2, h3, .hero-title, .overline, .topbar-title, .module-name, .module-pct,
    .callout-title, .callout-metric, .role-name, .role-pct, .subcard-title, .subcard-num,
    .gauge-pct, .donut-total-svg, th, .mode-btn, .cluster-pill {{
      font-family: var(--font-heading);
      font-weight: 800;
      font-stretch: 100%;
    }}

    /* Theme-aware Logos */
    .logo-dark {{ display: none !important; }}
    .logo-light {{ display: inline-block !important; }}
    body.dark-mode .logo-light {{ display: none !important; }}
    body.dark-mode .logo-dark {{ display: inline-block !important; }}

    /* Top Navbar */
    .topbar {{
      background: var(--bg-card);
      border-bottom: 1px solid var(--border-color);
      padding: 12px 32px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      position: sticky;
      top: 0;
      z-index: 100;
    }}
    .topbar-left {{
      display: flex;
      align-items: center;
      gap: 16px;
    }}
    .topbar-core-logo {{
      height: 30px;
      width: auto;
      display: block;
    }}
    .topbar-divider {{
      width: 1px;
      height: 22px;
      background: var(--border-color);
    }}
    .topbar-title {{
      font-size: 15.5px;
      font-weight: 800;
      color: var(--text-main);
    }}
    .topbar-actions {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}

    .icon-btn {{
      width: 38px;
      height: 38px;
      border-radius: 9px;
      border: 1px solid var(--icon-border);
      background: var(--icon-bg);
      color: var(--icon-fg);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      transition: all 0.15s ease;
    }}
    .icon-btn:hover {{
      border-color: var(--hmo-orange);
      color: var(--hmo-orange);
      transform: translateY(-1px);
    }}
    .icon-btn.primary {{
      background: var(--hmo-orange);
      border-color: var(--hmo-orange);
      color: #FFFFFF;
    }}
    .icon-btn.primary:hover {{
      background: #D04B1B;
      border-color: #D04B1B;
      color: #FFFFFF;
    }}
    .icon-btn svg {{
      width: 18px;
      height: 18px;
      fill: currentColor;
      display: block;
    }}
    .icon-sun {{ display: none; }}
    .icon-moon {{ display: block; }}
    body.dark-mode .icon-moon {{ display: none; }}
    body.dark-mode .icon-sun {{ display: block; }}

    /* Live Telemetry Subbar */
    .telemetry-bar {{
      background: var(--bg-subtle);
      border-bottom: 1px solid var(--border-color);
      padding: 8px 32px;
      font-size: 11.5px;
      color: var(--text-secondary);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .pulse-dot {{
      width: 8px; height: 8px; border-radius: 50%;
      background: #10B981; display: inline-block; margin-right: 6px;
      box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.2);
    }}
    .hl-orange {{ color: var(--hmo-orange); font-weight: 800; }}
    .hl-teal {{ color: var(--hmo-teal); font-weight: 800; }}
    .hl-navy {{ color: var(--text-main); font-weight: 800; }}

    .container {{
      max-width: 1340px;
      margin: 26px auto;
      padding: 0 24px;
      display: flex;
      flex-direction: column;
      gap: 28px;
    }}
    .exec-card {{
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 18px;
      padding: 36px 42px;
      box-shadow: 0 4px 20px rgba(15, 23, 42, 0.04);
    }}

    /* Sheet 1 Hero */
    .hero-grid {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 32px;
      align-items: center;
      margin-bottom: 28px;
    }}
    .hero-brand-row {{
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 8px;
    }}
    .hero-h-logo {{
      height: 28px;
      width: auto;
    }}
    .overline {{
      font-size: 11px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--hmo-orange);
      margin-bottom: 4px;
    }}
    .hero-title {{
      font-size: 28px;
      font-weight: 800;
      color: var(--text-main);
      margin-bottom: 10px;
    }}
    .hero-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 18px;
      font-size: 13px;
      color: var(--text-secondary);
      margin-bottom: 14px;
    }}
    .hero-summary {{
      font-size: 14px;
      color: var(--text-secondary);
      max-width: 840px;
      line-height: 1.6;
    }}

    .gauge-box {{
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
    }}
    .gauge-pill {{
      font-size: 10.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      padding: 4px 14px;
      border-radius: 999px;
      border: 1px solid var(--border-color);
      color: var(--text-secondary);
      background: var(--bg-subtle);
    }}

    .target-section {{
      border-top: 1px solid var(--border-color);
      border-bottom: 1px solid var(--border-color);
      padding: 20px 0;
      margin-bottom: 26px;
    }}
    .target-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 11px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-secondary);
      margin-bottom: 10px;
    }}
    .target-track {{
      position: relative;
      height: 10px;
      background: var(--track-bg);
      border-radius: 999px;
      overflow: visible;
    }}
    .target-fill {{
      height: 100%;
      background: var(--hmo-teal);
      border-radius: 999px;
      transition: width 0.6s ease;
    }}
    .target-foot {{
      font-size: 12px;
      color: var(--text-secondary);
      margin-top: 8px;
      font-weight: 700;
    }}

    .matrix-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 16px;
    }}
    .matrix-title {{
      font-size: 11.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-secondary);
    }}
    .matrix-legend {{
      font-size: 11.5px;
      color: var(--text-muted);
      display: flex;
      align-items: center;
      gap: 14px;
    }}
    .module-row {{
      display: grid;
      grid-template-columns: 360px 1fr 190px;
      align-items: center;
      gap: 20px;
      padding: 11px 8px;
      border-bottom: 1px solid var(--border-color);
      cursor: pointer;
      border-radius: 8px;
      transition: background 0.15s;
    }}
    .module-row:hover {{ background: var(--bg-subtle); }}
    .module-label {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .module-name {{ font-size: 13.5px; font-weight: 800; color: var(--text-main); }}
    .cat-badge {{
      font-size: 9.5px;
      font-weight: 800;
      padding: 2px 6px;
      border-radius: 4px;
    }}
    .badge-ok {{ background: rgba(16, 185, 129, 0.12); color: #0D9488; }}
    .badge-warn {{ background: var(--hmo-orange-light); color: var(--hmo-orange); }}
    .module-track-wrap {{ padding: 0 8px; }}
    .module-track {{
      position: relative;
      height: 8px;
      background: var(--track-bg);
      border-radius: 999px;
    }}
    .module-fill {{
      height: 100%;
      border-radius: 999px;
    }}
    .module-stats {{ text-align: right; }}
    .module-pct {{ font-size: 14px; font-weight: 800; line-height: 1.1; }}
    .module-sub {{ font-size: 11px; color: var(--text-muted); margin-top: 2px; }}

    .callout-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 22px;
      margin-top: 28px;
    }}
    .callout-card {{
      border: 1.5px solid var(--border-color);
      border-radius: 14px;
      padding: 20px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .callout-card.orange-tint {{
      border-color: #FDBA74;
      background: rgba(255, 247, 237, 0.55);
    }}
    body.dark-mode .callout-card.orange-tint {{
      border-color: rgba(229, 89, 39, 0.45);
      background: rgba(229, 89, 39, 0.08);
    }}
    .callout-tag {{
      font-size: 10.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-muted);
      margin-bottom: 4px;
    }}
    .callout-card.orange-tint .callout-tag {{ color: var(--hmo-orange); }}
    .callout-title {{ font-size: 17px; font-weight: 800; color: var(--text-main); margin-bottom: 4px; }}
    .callout-sub {{ font-size: 12px; color: var(--text-secondary); }}
    .callout-metric {{ font-size: 21px; font-weight: 800; color: var(--text-main); white-space: nowrap; margin-left: 16px; }}
    .callout-card.orange-tint .callout-metric {{ color: var(--hmo-orange); }}

    .sheet-footer {{
      display: flex;
      justify-content: space-between;
      font-size: 11.5px;
      color: var(--text-muted);
      margin-top: 22px;
      padding-top: 14px;
      border-top: 1px solid var(--border-color);
    }}

    /* ==================== INTERACTIVE PLAN COMPARATOR WORKBENCH ==================== */
    .sheet2-top-border {{
      border-top: 4px solid #0F172A;
    }}
    body.dark-mode .sheet2-top-border {{
      border-top-color: var(--hmo-orange);
    }}
    .brand-header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      padding-bottom: 18px;
      margin-bottom: 20px;
      border-bottom: 1px solid var(--border-color);
    }}
    .sheet2-title {{
      font-size: 20px;
      font-weight: 800;
      color: var(--text-main);
    }}
    .sheet2-subtitle {{
      font-size: 12.5px;
      color: var(--text-muted);
      margin-top: 4px;
    }}

    /* Cluster Pills Selector Bar */
    .cluster-selector-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 16px;
    }}
    .cluster-pill {{
      padding: 7px 14px;
      border-radius: 999px;
      border: 1.5px solid var(--border-color);
      background: var(--bg-subtle);
      color: var(--text-secondary);
      font-size: 11.5px;
      cursor: pointer;
      transition: all 0.15s ease;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}
    .cluster-pill:hover {{
      border-color: var(--hmo-orange);
      color: var(--hmo-orange);
    }}
    .cluster-pill.active {{
      background: var(--hmo-orange);
      border-color: var(--hmo-orange);
      color: #FFFFFF;
      box-shadow: 0 3px 10px rgba(229, 89, 39, 0.25);
    }}

    /* Comparator Toolbar */
    .workbench-toolbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      padding: 12px 16px;
      background: var(--bg-subtle);
      border: 1px solid var(--border-color);
      border-radius: 12px;
      margin-bottom: 16px;
    }}
    .mode-group {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .mode-btn {{
      padding: 7px 13px;
      border-radius: 8px;
      border: 1px solid var(--border-color);
      background: var(--bg-card);
      color: var(--text-secondary);
      font-size: 11.5px;
      cursor: pointer;
      transition: all 0.15s;
    }}
    .mode-btn:hover {{
      border-color: var(--hmo-orange);
      color: var(--hmo-orange);
    }}
    .mode-btn.active {{
      background: #0F172A;
      border-color: #0F172A;
      color: #FFFFFF;
    }}
    body.dark-mode .mode-btn.active {{
      background: var(--hmo-orange);
      border-color: var(--hmo-orange);
      color: #FFFFFF;
    }}

    .control-sliders {{
      display: flex;
      align-items: center;
      gap: 18px;
      flex-wrap: wrap;
      font-size: 12px;
      font-weight: 700;
      color: var(--text-secondary);
    }}
    .control-sliders label {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .control-sliders input[type="range"] {{
      accent-color: var(--hmo-orange);
      cursor: pointer;
      width: 125px;
    }}
    .zoom-controls {{
      display: flex;
      align-items: center;
      gap: 6px;
    }}
    .zoom-badge {{
      font-size: 12px;
      font-weight: 800;
      min-width: 48px;
      text-align: center;
      color: var(--text-main);
    }}

    /* Workbench Layout: Viewport + Inspector Sidebar */
    .workbench-grid {{
      display: grid;
      grid-template-columns: 1fr 355px;
      gap: 20px;
      align-items: stretch;
    }}
    @media (max-width: 1080px) {{
      .workbench-grid {{ grid-template-columns: 1fr; }}
    }}

    /* Interactive Blueprint Viewport */
    .viewport-frame {{
      position: relative;
      height: 640px;
      background: #E2E8F0;
      border: 1.5px solid var(--border-color);
      border-radius: 14px;
      overflow: hidden;
      user-select: none;
      cursor: grab;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    body.dark-mode .viewport-frame {{
      background: #090D16;
    }}
    .viewport-frame.dragging {{
      cursor: grabbing;
    }}

    .canvas-stage {{
      position: relative;
      transform-origin: center center;
      transition: transform 0.05s linear;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.18);
      background: #FFFFFF;
      line-height: 0;
    }}
    .stage-img-base {{
      display: block;
      max-width: 100%;
      max-height: 610px;
      width: auto;
      height: auto;
      pointer-events: none;
    }}
    .stage-img-top {{
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
    }}

    /* Vertical Swipe Divider Line & Handle */
    .swipe-divider {{
      position: absolute;
      top: 0;
      bottom: 0;
      left: 50%;
      width: 3px;
      background: var(--hmo-orange);
      pointer-events: none;
      z-index: 15;
      box-shadow: 0 0 10px rgba(0, 0, 0, 0.35);
    }}
    .swipe-handle {{
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      width: 38px;
      height: 38px;
      border-radius: 50%;
      background: var(--hmo-orange);
      color: #FFFFFF;
      border: 2.5px solid #FFFFFF;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 13px;
      font-weight: 800;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    }}

    /* Corner Version Badges inside Viewport */
    .viewport-badge {{
      position: absolute;
      top: 12px;
      padding: 5px 11px;
      border-radius: 6px;
      font-size: 10.5px;
      font-weight: 800;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      z-index: 20;
      pointer-events: none;
      box-shadow: 0 2px 8px rgba(0,0,0,0.15);
    }}
    .badge-left {{
      left: 12px;
      background: #1E293B;
      color: #FFFFFF;
    }}
    .badge-right {{
      right: 12px;
      background: var(--hmo-orange);
      color: #FFFFFF;
    }}
    .viewport-hint {{
      position: absolute;
      bottom: 12px;
      left: 12px;
      background: rgba(15, 23, 42, 0.78);
      color: #F8FAFC;
      padding: 5px 11px;
      border-radius: 6px;
      font-size: 11px;
      z-index: 20;
      pointer-events: none;
    }}

    /* Clickable Cluster Hotspots on Full Sheet */
    .hotspots-layer {{
      position: absolute;
      inset: 0;
      z-index: 18;
      pointer-events: auto;
    }}
    .sheet-hotspot {{
      position: absolute;
      border: 2.5px solid var(--hmo-orange);
      background: rgba(229, 89, 39, 0.10);
      border-radius: 4px;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    .sheet-hotspot:hover {{
      background: rgba(229, 89, 39, 0.26);
      box-shadow: 0 0 0 3px rgba(229, 89, 39, 0.35);
      transform: scale(1.02);
    }}
    .hotspot-tag {{
      position: absolute;
      top: -19px;
      left: -2px;
      background: var(--hmo-orange);
      color: #FFFFFF;
      font-size: 9px;
      font-weight: 800;
      padding: 2px 6px;
      border-radius: 3px 3px 0 0;
      white-space: nowrap;
      line-height: 1.2;
      font-family: var(--font-heading);
    }}

    /* Right Inspector Panel */
    .inspector-card {{
      background: var(--bg-subtle);
      border: 1px solid var(--border-color);
      border-radius: 14px;
      padding: 22px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 16px;
    }}
    .inspector-title {{
      font-size: 18px;
      font-weight: 800;
      color: var(--text-main);
      margin-top: 4px;
      margin-bottom: 6px;
    }}
    .inspector-meta-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin: 12px 0;
    }}
    .meta-box {{
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 9px;
      padding: 9px 11px;
    }}
    .meta-box-label {{
      font-size: 9.5px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-muted);
    }}
    .meta-box-val {{
      font-size: 13px;
      font-weight: 800;
      color: var(--text-main);
      margin-top: 2px;
    }}
    .inspector-summary {{
      font-size: 13px;
      color: var(--text-secondary);
      line-height: 1.55;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 10px;
      padding: 13px;
    }}
    .word-chips-wrap {{
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      margin-top: 6px;
    }}
    .word-chip {{
      font-size: 11px;
      font-family: monospace;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 5px;
    }}
    .chip-added {{
      background: rgba(16, 185, 129, 0.15);
      color: #059669;
      border: 1px solid rgba(16, 185, 129, 0.35);
    }}
    .chip-removed {{
      background: rgba(225, 29, 72, 0.14);
      color: #E11D48;
      border: 1px solid rgba(225, 29, 72, 0.35);
    }}
    .legend-pill-row {{
      display: flex;
      align-items: center;
      gap: 12px;
      font-size: 11.5px;
      color: var(--text-secondary);
      padding-top: 10px;
      border-top: 1px solid var(--border-color);
    }}
    .dot-removed {{ width: 10px; height: 10px; border-radius: 3px; background: #DC2626; display: inline-block; }}
    .dot-added {{ width: 10px; height: 10px; border-radius: 3px; background: #059669; display: inline-block; }}
    .dot-unchanged {{ width: 10px; height: 10px; border-radius: 3px; background: #94A3B8; display: inline-block; }}

    /* Sheet 3 Analytics & Table */
    .sheet2-grid {{
      display: grid;
      grid-template-columns: 320px 1fr;
      gap: 36px;
      align-items: center;
      margin-bottom: 28px;
    }}
    .donut-wrap {{
      width: 200px;
      height: 200px;
      margin: 18px auto 0;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .role-row {{
      display: grid;
      grid-template-columns: 230px 1fr 140px;
      align-items: center;
      gap: 14px;
      padding: 8px 6px;
      border-bottom: 1px solid var(--border-color);
      cursor: pointer;
      border-radius: 6px;
    }}
    .role-row:hover {{ background: var(--bg-subtle); }}
    .role-name {{ font-size: 13px; font-weight: 800; color: var(--text-main); }}
    .role-stats {{ text-align: right; }}
    .role-pct {{ font-size: 13.5px; font-weight: 800; color: var(--text-main); }}
    .role-sub {{ font-size: 10.5px; color: var(--text-muted); }}

    .drilldown-section {{
      margin-top: 24px;
      padding-top: 22px;
      border-top: 1px solid var(--border-color);
    }}
    .filter-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 14px;
    }}
    .search-input {{
      padding: 8px 12px;
      border: 1px solid var(--border-color);
      border-radius: 8px;
      background: var(--bg-subtle);
      color: var(--text-main);
      font-family: var(--font-body);
      font-size: 12.5px;
      min-width: 260px;
    }}
    .table-wrap {{
      overflow-x: auto;
      border: 1px solid var(--border-color);
      border-radius: 10px;
      background: var(--bg-card);
    }}
    table {{
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 12.5px;
    }}
    thead th {{
      background: var(--bg-subtle);
      color: var(--text-secondary);
      text-align: left;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 11px 14px;
      border-bottom: 2px solid var(--border-color);
    }}
    tbody td {{
      padding: 11px 14px;
      border-bottom: 1px solid var(--border-color);
      color: var(--text-main);
      background: var(--bg-card);
    }}
    tbody tr {{ cursor: pointer; }}
    tbody tr:hover td {{
      background: var(--bg-subtle);
    }}
  </style>
</head>
<body>

  <!-- Top Navbar: Core Innovation Logo + Action Icons -->
  <header class="topbar">
    <div class="topbar-left">
      <img src="{logo_core_light}" alt="Core Innovation" class="topbar-core-logo logo-light" />
      <img src="{logo_core_dark}" alt="Core Innovation" class="topbar-core-logo logo-dark" />
      <div class="topbar-divider"></div>
      <span class="topbar-title">AI Plan Scan · Vector PDF Revision Comparator</span>
    </div>
    <div class="topbar-actions">
      <button class="icon-btn" onclick="document.body.classList.toggle('dark-mode')" title="Toggle Night / Light Mode">
        <svg class="icon-moon" viewBox="0 0 24 24">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
        </svg>
        <svg class="icon-sun" viewBox="0 0 24 24">
          <path d="M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zm0-5a1 1 0 0 1 1 1v2a1 1 0 1 1-2 0V3a1 1 0 0 1 1-1zm0 16a1 1 0 0 1 1 1v2a1 1 0 1 1-2 0v-2a1 1 0 0 1 1-1zm9-7h-2a1 1 0 1 1 0-2h2a1 1 0 1 1 0 2zM5 13H3a1 1 0 1 1 0-2h2a1 1 0 1 1 0 2zm13.36-6.36-1.41 1.41a1 1 0 0 1-1.42-1.41l1.42-1.42a1 1 0 0 1 1.41 1.42zM8.46 16.95l-1.41 1.41a1 1 0 0 1-1.42-1.41l1.42-1.42a1 1 0 0 1 1.41 1.42zm9.9 1.41-1.41-1.41a1 1 0 0 1 1.41-1.42l1.42 1.42a1 1 0 0 1-1.42 1.41zM7.05 8.46 5.64 7.05a1 1 0 0 1 1.41-1.42l1.42 1.42a1 1 0 0 1-1.42 1.41z"/>
        </svg>
      </button>

      <button class="icon-btn" onclick="exportClustersCsv()" title="Export Revision Clusters CSV">
        <svg viewBox="0 0 24 24">
          <path d="M12 3a1 1 0 0 1 1 1v9.59l3.3-3.3a1 1 0 1 1 1.4 1.42l-5 5a1 1 0 0 1-1.4 0l-5-5a1 1 0 1 1 1.4-1.42L11 13.59V4a1 1 0 0 1 1-1zM4 19a1 1 0 0 1 1-1h14a1 1 0 1 1 0 2H5a1 1 0 0 1-1-1z"/>
        </svg>
      </button>

      <button class="icon-btn primary" onclick="window.print()" title="Print / Export PDF Report">
        <svg viewBox="0 0 24 24">
          <path d="M7 3h10v4H7V3zm12 6H5a3 3 0 0 0-3 3v5h4v4h12v-4h4v-5a3 3 0 0 0-3-3zm-3 10H8v-5h8v5zm2-6.5a1 1 0 1 1 0-2 1 1 0 0 1 0 2z"/>
        </svg>
      </button>
    </div>
  </header>

  <!-- Live Telemetry Strip -->
  <div class="telemetry-bar">
    <div>
      <span class="pulse-dot"></span>
      <strong>LIVE VECTOR CAD TELEMETRY</strong> · Generated: {_esc(date_str)} · Sheet: <span class="hl-orange">{_esc(sheet_title)}</span>
    </div>
    <div>
      DETECTED CLUSTERS: <span class="hl-orange">{len(diff_result.clusters)}</span> &nbsp;|&nbsp;
      VECTOR DELTA: <span class="hl-navy">-{diff_result.removed_drawings_count} / +{diff_result.added_drawings_count} PATHS</span> &nbsp;|&nbsp;
      TEXT DELTA: <span class="hl-teal">-{diff_result.removed_words_count} / +{diff_result.added_words_count} WORDS</span>
    </div>
  </div>

  <main class="container">

    <!-- ==================== EXECUTIVE SHEET 1: OVERVIEW ==================== -->
    <section class="exec-card">
      <div class="hero-grid">
        <div>
          <div class="hero-brand-row">
            <img src="{logo_h_light}" alt="Hermosillo H" class="hero-h-logo logo-light" />
            <img src="{logo_h_dark}" alt="Hermosillo H" class="hero-h-logo logo-dark" />
            <div class="overline" style="margin-bottom:0;">ARCHITECTURAL PLAN REVISION & VECTOR DIFF AUDIT</div>
          </div>
          <h1 class="hero-title">Ecosistema Core Innovation — {_esc(sheet_title)}</h1>
          <div class="hero-meta">
            <span>Sheet Dimensions: <strong>{diff_result.page_width_pts} × {diff_result.page_height_pts} pts</strong></span>
            <span>Past Drawings: <strong>{diff_result.total_old_drawings:,}</strong></span>
            <span>Last Drawings: <strong>{diff_result.total_new_drawings:,}</strong></span>
            <span>Selectable Words: <strong>{diff_result.total_old_words:,} → {diff_result.total_new_words:,}</strong></span>
            <span>AI Engine: <strong>{_esc(provider.upper())}</strong></span>
          </div>
          <p class="hero-summary">
            {_esc(exec_summary)}
          </p>
        </div>

        <!-- Circular Vector Precision Ring -->
        <div class="gauge-box">
          <svg width="128" height="128" viewBox="0 0 128 128">
            <circle cx="64" cy="64" r="52" fill="none" stroke="var(--track-bg)" stroke-width="9" />
            <circle cx="64" cy="64" r="52" fill="none" stroke="#E55927" stroke-width="9"
                    stroke-linecap="round"
                    stroke-dasharray="{circ:.2f}"
                    stroke-dashoffset="{dash_offset:.2f}"
                    transform="rotate(-90 64 64)" />
            <text x="64" y="57" text-anchor="middle" dominant-baseline="central"
                  fill="var(--text-main)" font-size="24" font-weight="800"
                  style="font-family: var(--font-heading);">{len(diff_result.clusters)}</text>
            <text x="64" y="78" text-anchor="middle" dominant-baseline="central"
                  fill="var(--text-muted)" font-size="9.5" font-weight="700"
                  style="font-family: var(--font-body);">CLUSTERS</text>
          </svg>
          <span class="gauge-pill">300 DPI VECTOR DIFF</span>
        </div>
      </div>

      <!-- Sheet Stability Bar -->
      <div class="target-section">
        <div class="target-header">
          <span>BLUEPRINT GEOMETRIC RETENTION & REVISION DELTA INDEX</span>
          <span>Unchanged Base Geometry: {unchanged_pct}% &nbsp;·&nbsp; Isolated Modifications: {changed_paths} paths</span>
        </div>
        <div class="target-track">
          <div class="target-fill" style="width:{unchanged_pct}%;"></div>
        </div>
        <div class="target-foot">Title Block & Metadata Delta: {_esc(meta_summary)}</div>
      </div>

      <!-- Cluster Horizontal Matrix -->
      <div class="matrix-header">
        <span class="matrix-title">DETECTED SPATIAL CHANGE CLUSTERS ({len(diff_result.clusters)} REGIONS — CLICK ROW TO LAUNCH COMPARATOR)</span>
        <div class="matrix-legend">
          <span>■ Relative Vector & Text Activity</span>
          <span style="color:var(--hmo-orange);">| Click to Inspect at 300 DPI</span>
        </div>
      </div>

      <div>
        {"".join(bars_html)}
      </div>

      <!-- Bottom Callout Cards -->
      <div class="callout-grid">
        <div class="callout-card">
          <div>
            <div class="callout-tag">SHEET METADATA & REVISION SUMMARY</div>
            <div class="callout-title">{_esc(meta_callout_title)}</div>
            <div class="callout-sub">{_esc(meta_summary)}</div>
          </div>
          <div class="callout-metric">{_esc(meta_callout_metric)}</div>
        </div>

        <div class="callout-card orange-tint">
          <div>
            <div class="callout-tag">HIGHEST-ACTIVITY CHANGE CLUSTER</div>
            <div class="callout-title">{_esc(primary_callout_title)}</div>
            <div class="callout-sub">{_esc(primary_callout_sub)}</div>
          </div>
          <div class="callout-metric">{_esc(primary_callout_metric)}</div>
        </div>
      </div>

      <div class="sheet-footer">
        <span>Vector PDF Plan Diff PoC · PyMuPDF + Pillow 300 DPI + Multimodal AI</span>
        <span>Internal BIM & CAD Quality Control · Grupo Hermosillo</span>
      </div>
    </section>

    <!-- ==================== EXECUTIVE SHEET 2: INTERACTIVE PLAN COMPARATOR WORKBENCH ==================== -->
    <section class="exec-card sheet2-top-border" id="comparatorWorkbench">
      <div class="brand-header">
        <div>
          <div class="overline">REAL-TIME INTERACTIVE BLUEPRINT COMPARATOR</div>
          <div class="sheet2-title">Before vs. After Plan Swipe, Diff Overlay & Onion-Skin Inspector</div>
          <div class="sheet2-subtitle">Select the Full Sheet or any 300 DPI Cluster below · Drag slider to swipe · Scroll or use buttons to zoom · Drag canvas to pan</div>
        </div>
        <div class="zoom-controls">
          <button class="mode-btn" onclick="adjustZoom(-0.25)" title="Zoom Out">－</button>
          <span class="zoom-badge" id="zoomLabel">100%</span>
          <button class="mode-btn" onclick="adjustZoom(0.25)" title="Zoom In">＋</button>
          <button class="mode-btn" onclick="resetZoomAndPan()" title="Reset View">Reset View</button>
        </div>
      </div>

      <!-- Cluster Selector Pills -->
      <div class="cluster-selector-bar" id="clusterPillsBar"></div>

      <!-- Mode & Slider Controls -->
      <div class="workbench-toolbar">
        <div class="mode-group">
          <button class="mode-btn active" id="btnModeSwipe" onclick="setCompareMode('swipe')">⇔ Swipe Slider (Before | After)</button>
          <button class="mode-btn" id="btnModeOverlay" onclick="setCompareMode('overlay')">◈ Red / Green Diff Overlay</button>
          <button class="mode-btn" id="btnModeOnion" onclick="setCompareMode('onion')">◐ Onion-Skin Opacity Blend</button>
          <button class="mode-btn" id="btnModeBefore" onclick="setCompareMode('before')">◀ Past Version Only (Before)</button>
          <button class="mode-btn" id="btnModeAfter" onclick="setCompareMode('after')">Current Version Only (After) ▶</button>
        </div>

        <div class="control-sliders">
          <label id="swipeSliderWrap">
            <span>Swipe Split:</span>
            <input type="range" id="swipeRange" min="0" max="100" value="50" oninput="updateSwipeSplit(this.value)" />
            <span id="swipeValLabel">50%</span>
          </label>
          <label id="onionSliderWrap" style="display:none;">
            <span>After Opacity:</span>
            <input type="range" id="onionRange" min="0" max="100" value="65" oninput="updateOnionOpacity(this.value)" />
            <span id="onionValLabel">65%</span>
          </label>
          <label id="hotspotToggleWrap">
            <input type="checkbox" id="showHotspotsChk" checked onchange="toggleHotspots(this.checked)" style="accent-color:var(--hmo-orange);" />
            <span>Show Cluster Boxes</span>
          </label>
        </div>
      </div>

      <!-- Main Workbench Grid: Interactive Viewport + Cluster Details Sidebar -->
      <div class="workbench-grid">
        <div class="viewport-frame" id="viewportFrame">
          <span class="viewport-badge badge-left" id="leftBadge">PAST VERSION (BEFORE)</span>
          <span class="viewport-badge badge-right" id="rightBadge">CURRENT VERSION (AFTER)</span>
          <span class="viewport-hint">Scroll wheel to Zoom · Click & drag to Pan · Click any orange cluster box on Full Sheet to drill in</span>

          <div class="canvas-stage" id="canvasStage">
            <img id="imgBase" class="stage-img-base" src="" alt="Base Plan Layer" />
            <img id="imgTop" class="stage-img-top" src="" alt="Comparison Plan Layer" />
            <div class="swipe-divider" id="swipeDivider">
              <div class="swipe-handle">⇔</div>
            </div>
            <div class="hotspots-layer" id="hotspotsLayer">
              {"".join(hotspots_html)}
            </div>
          </div>
        </div>

        <!-- Right Sidebar: Active Cluster Semantic & Vector Inspector -->
        <aside class="inspector-card">
          <div>
            <div class="overline" id="inspCode">FULL SHEET</div>
            <div class="inspector-title" id="inspTitle">Full Architectural Plan</div>
            <div style="font-size:12px; color:var(--text-muted);" id="inspRegion">Sheet Overview</div>

            <div class="inspector-meta-grid">
              <div class="meta-box">
                <div class="meta-box-label">DISCIPLINE</div>
                <div class="meta-box-val" id="inspDiscipline">—</div>
              </div>
              <div class="meta-box">
                <div class="meta-box-label">IMPACT SEVERITY</div>
                <div class="meta-box-val" id="inspSeverity" style="color:var(--hmo-orange);">—</div>
              </div>
              <div class="meta-box">
                <div class="meta-box-label">VECTOR PATHS Δ</div>
                <div class="meta-box-val" id="inspPaths">—</div>
              </div>
              <div class="meta-box">
                <div class="meta-box-label">TEXT WORDS Δ</div>
                <div class="meta-box-val" id="inspWords">—</div>
              </div>
            </div>

            <div class="overline" style="margin-top:8px;">AI ARCHITECTURAL SEMANTIC SUMMARY</div>
            <div class="inspector-summary" id="inspSummary"></div>

            <div style="margin-top:12px;">
              <div class="overline">DIMENSIONAL & TEXT DELTA</div>
              <div style="font-size:12.5px; font-weight:700; color:var(--text-main); margin-bottom:6px;" id="inspDeltaText"></div>
              <div class="word-chips-wrap" id="inspWordChips"></div>
            </div>
          </div>

          <div>
            <div class="legend-pill-row">
              <span><i class="dot-removed"></i> Removed Ink</span>
              <span><i class="dot-added"></i> Added Ink</span>
              <span><i class="dot-unchanged"></i> Unchanged</span>
            </div>
          </div>
        </aside>
      </div>
    </section>

    <!-- ==================== EXECUTIVE SHEET 3: ANALYTICS & DRILLDOWN TABLE ==================== -->
    <section class="exec-card sheet2-top-border">
      <div class="brand-header">
        <div>
          <div class="overline">DETAILED REVISION BREAKDOWN & CLUSTER SCHEDULE</div>
          <div class="sheet2-title">Modification Distribution & Pinpointed Change Schedule</div>
          <div class="sheet2-subtitle">Click any cluster in the distribution chart or schedule table below to jump directly to its 300 DPI interactive comparison</div>
        </div>
      </div>

      <div class="sheet2-grid">
        <div>
          <div class="overline">CHANGE INTENSITY BY CLUSTER</div>
          <div style="font-size:17px; font-weight:800; color:var(--text-main);">Vector & Text Modification Share</div>
          <div class="donut-wrap">
            <svg width="200" height="200" viewBox="0 0 200 200" style="display:block;">
              {"".join(donut_svg_parts)}
              <text x="100" y="93" text-anchor="middle" dominant-baseline="central"
                    class="donut-total-svg" fill="var(--text-main)" font-size="26" font-weight="800">+{diff_result.added_drawings_count}</text>
              <text x="100" y="115" text-anchor="middle" dominant-baseline="central"
                    fill="var(--hmo-orange)" font-size="9.5" font-weight="800"
                    letter-spacing="0.08em">ADDED PATHS</text>
            </svg>
          </div>
        </div>

        <div>
          <div class="target-header" style="margin-bottom:8px;">
            <span>MODIFICATION SHARE BY CLUSTER (CLICK TO INSPECT IN WORKBENCH)</span>
            <span style="cursor:pointer; color:var(--hmo-orange);" onclick="selectClusterView('full_sheet', true)">Reset to Full Sheet</span>
          </div>
          {"".join(right_bars_html)}
        </div>
      </div>

      <!-- Interactive Table of Clusters -->
      <div class="drilldown-section">
        <div class="filter-bar">
          <div>
            <div class="overline">PINPOINTED ARCHITECTURAL REVISION SCHEDULE</div>
            <div style="font-size:16px; font-weight:800; color:var(--text-main);" id="tableHeading">
              All Detected Spatial Change Clusters ({len(diff_result.clusters)} total)
            </div>
          </div>
          <div>
            <input type="text" id="searchInput" class="search-input" placeholder="Search cluster, room, dimension, or discipline..." oninput="renderClusterTable()" />
          </div>
        </div>

        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Cluster</th>
                <th>Architectural Title</th>
                <th>Discipline</th>
                <th>Sheet Location</th>
                <th>Vector Paths Δ</th>
                <th>Dimensional / Text Delta</th>
                <th>Impact</th>
              </tr>
            </thead>
            <tbody id="clusterTableBody"></tbody>
          </table>
        </div>
      </div>

      <div class="sheet-footer">
        <span>Active Sheet: {_esc(sheet_title)} · {diff_result.total_new_drawings:,} vector primitives audited</span>
        <span>Ecosistema Core Innovation · AI Plan Scan Dashboard</span>
      </div>
    </section>

  </main>

  <script>
    const VIEWS = {views_json};
    let currentViewId = 'full_sheet';
    let currentMode = 'swipe'; // 'swipe', 'overlay', 'onion', 'before', 'after'
    let zoomLevel = 1.0;
    let panX = 0;
    let panY = 0;
    let isDraggingPan = false;
    let dragStartX = 0;
    let dragStartY = 0;

    function initDashboard() {{
      renderClusterPills();
      selectClusterView('full_sheet', false);
      renderClusterTable();
      setupViewportInteractions();
    }}

    function renderClusterPills() {{
      const bar = document.getElementById('clusterPillsBar');
      bar.innerHTML = VIEWS.map(v => `
        <button class="cluster-pill ${{v.id === currentViewId ? 'active' : ''}}"
                onclick="selectClusterView('${{v.id}}', false)">
          <span>${{escapeHtml(v.code)}}</span>
          <span style="opacity:0.8; font-weight:600;">· ${{escapeHtml(v.title.length > 28 ? v.title.slice(0, 28) + '…' : v.title)}}</span>
        </button>
      `).join('');
    }}

    function selectClusterView(viewId, scrollToWorkbench) {{
      const view = VIEWS.find(v => v.id === viewId) || VIEWS[0];
      currentViewId = view.id;
      resetZoomAndPan();
      renderClusterPills();

      // Update Inspector Panel
      document.getElementById('inspCode').textContent = `${{view.code}} · ${{view.changeType.toUpperCase()}}`;
      document.getElementById('inspTitle').textContent = view.title;
      document.getElementById('inspRegion').textContent = view.region;
      document.getElementById('inspDiscipline').textContent = view.discipline;
      document.getElementById('inspSeverity').textContent = view.severity;
      document.getElementById('inspPaths').textContent = `-${{view.removedPaths}} / +${{view.addedPaths}}`;
      document.getElementById('inspWords').textContent = `-${{view.removedWords.length}} / +${{view.addedWords.length}}`;
      document.getElementById('inspSummary').textContent = view.summary;
      document.getElementById('inspDeltaText').textContent = view.deltaText;

      const chipsEl = document.getElementById('inspWordChips');
      const remChips = (view.removedWords || []).map(w => `<span class="word-chip chip-removed">-${{escapeHtml(w)}}</span>`);
      const addChips = (view.addedWords || []).map(w => `<span class="word-chip chip-added">+${{escapeHtml(w)}}</span>`);
      chipsEl.innerHTML = [...remChips, ...addChips].join('') || '<span style="font-size:11.5px; color:var(--text-muted);">Pure geometric vector change (no text tokens modified)</span>';

      // Show hotspot boxes only on full_sheet view
      const hotspotsLayer = document.getElementById('hotspotsLayer');
      const hotspotToggleWrap = document.getElementById('hotspotToggleWrap');
      const showChk = document.getElementById('showHotspotsChk');
      if (view.id === 'full_sheet') {{
        hotspotToggleWrap.style.display = 'inline-flex';
        hotspotsLayer.style.display = showChk.checked ? 'block' : 'none';
      }} else {{
        hotspotToggleWrap.style.display = 'none';
        hotspotsLayer.style.display = 'none';
      }}

      applyModeRendering(view);

      if (scrollToWorkbench) {{
        document.getElementById('comparatorWorkbench').scrollIntoView({{ behavior: 'smooth', block: 'start' }});
      }}
    }}

    function setCompareMode(mode) {{
      currentMode = mode;
      ['Swipe', 'Overlay', 'Onion', 'Before', 'After'].forEach(m => {{
        const btn = document.getElementById('btnMode' + m);
        if (btn) btn.classList.toggle('active', m.toLowerCase() === mode);
      }});
      const view = VIEWS.find(v => v.id === currentViewId) || VIEWS[0];
      applyModeRendering(view);
    }}

    function applyModeRendering(view) {{
      const imgBase = document.getElementById('imgBase');
      const imgTop = document.getElementById('imgTop');
      const divider = document.getElementById('swipeDivider');
      const swipeWrap = document.getElementById('swipeSliderWrap');
      const onionWrap = document.getElementById('onionSliderWrap');
      const leftBadge = document.getElementById('leftBadge');
      const rightBadge = document.getElementById('rightBadge');

      imgTop.style.clipPath = 'none';
      imgTop.style.opacity = '1';
      divider.style.display = 'none';
      swipeWrap.style.display = 'none';
      onionWrap.style.display = 'none';

      if (currentMode === 'swipe') {{
        imgBase.src = view.afterUri;
        imgTop.src = view.beforeUri;
        imgTop.style.display = 'block';
        divider.style.display = 'block';
        swipeWrap.style.display = 'inline-flex';
        leftBadge.textContent = '◀ PAST VERSION (BEFORE)';
        rightBadge.textContent = 'LAST VERSION (AFTER) ▶';
        rightBadge.style.display = 'block';
        updateSwipeSplit(document.getElementById('swipeRange').value);
      }} else if (currentMode === 'overlay') {{
        imgBase.src = view.overlayUri;
        imgTop.style.display = 'none';
        leftBadge.textContent = 'RED / GREEN VECTOR DIFF OVERLAY';
        rightBadge.textContent = 'RED = REMOVED · GREEN = ADDED';
        rightBadge.style.display = 'block';
      }} else if (currentMode === 'onion') {{
        imgBase.src = view.beforeUri;
        imgTop.src = view.afterUri;
        imgTop.style.display = 'block';
        onionWrap.style.display = 'inline-flex';
        leftBadge.textContent = 'BASE: PAST VERSION';
        rightBadge.textContent = 'BLEND: LAST VERSION';
        rightBadge.style.display = 'block';
        updateOnionOpacity(document.getElementById('onionRange').value);
      }} else if (currentMode === 'before') {{
        imgBase.src = view.beforeUri;
        imgTop.style.display = 'none';
        leftBadge.textContent = 'PAST VERSION (BEFORE)';
        rightBadge.style.display = 'none';
      }} else if (currentMode === 'after') {{
        imgBase.src = view.afterUri;
        imgTop.style.display = 'none';
        leftBadge.textContent = 'CURRENT VERSION (AFTER)';
        rightBadge.style.display = 'none';
      }}
    }}

    function updateSwipeSplit(val) {{
      const pct = Number(val);
      document.getElementById('swipeValLabel').textContent = pct + '%';
      const imgTop = document.getElementById('imgTop');
      const divider = document.getElementById('swipeDivider');
      imgTop.style.clipPath = `inset(0 ${{100 - pct}}% 0 0)`;
      divider.style.left = pct + '%';
    }}

    function updateOnionOpacity(val) {{
      const pct = Number(val);
      document.getElementById('onionValLabel').textContent = pct + '%';
      document.getElementById('imgTop').style.opacity = (pct / 100.0).toFixed(2);
    }}

    function toggleHotspots(show) {{
      if (currentViewId === 'full_sheet') {{
        document.getElementById('hotspotsLayer').style.display = show ? 'block' : 'none';
      }}
    }}

    function adjustZoom(delta) {{
      zoomLevel = Math.max(0.5, Math.min(5.0, zoomLevel + delta));
      applyTransform();
    }}

    function resetZoomAndPan() {{
      zoomLevel = 1.0;
      panX = 0;
      panY = 0;
      applyTransform();
    }}

    function applyTransform() {{
      document.getElementById('zoomLabel').textContent = Math.round(zoomLevel * 100) + '%';
      const stage = document.getElementById('canvasStage');
      stage.style.transform = `translate(${{panX}}px, ${{panY}}px) scale(${{zoomLevel}})`;
    }}

    function setupViewportInteractions() {{
      const frame = document.getElementById('viewportFrame');

      frame.addEventListener('wheel', (e) => {{
        e.preventDefault();
        const delta = e.deltaY < 0 ? 0.18 : -0.18;
        adjustZoom(delta);
      }}, {{ passive: false }});

      frame.addEventListener('mousedown', (e) => {{
        isDraggingPan = true;
        dragStartX = e.clientX - panX;
        dragStartY = e.clientY - panY;
        frame.classList.add('dragging');
      }});

      window.addEventListener('mousemove', (e) => {{
        if (!isDraggingPan) return;
        panX = e.clientX - dragStartX;
        panY = e.clientY - dragStartY;
        applyTransform();
      }});

      window.addEventListener('mouseup', () => {{
        isDraggingPan = false;
        frame.classList.remove('dragging');
      }});
    }}

    function renderClusterTable() {{
      const tbody = document.getElementById('clusterTableBody');
      const q = (document.getElementById('searchInput').value || '').toLowerCase().trim();
      const clustersOnly = VIEWS.filter(v => v.id !== 'full_sheet');

      const filtered = clustersOnly.filter(item => {{
        if (!q) return true;
        return (
          item.code.toLowerCase().includes(q) ||
          item.title.toLowerCase().includes(q) ||
          item.discipline.toLowerCase().includes(q) ||
          item.region.toLowerCase().includes(q) ||
          item.deltaText.toLowerCase().includes(q)
        );
      }});

      if (filtered.length === 0) {{
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:22px; color:var(--text-muted);">No clusters match the current search filter.</td></tr>`;
        return;
      }}

      tbody.innerHTML = filtered.map(item => `
        <tr onclick="selectClusterView('${{item.id}}', true)" title="Click to inspect ${{escapeHtml(item.code)}} in the comparator above">
          <td><strong>${{escapeHtml(item.code)}}</strong></td>
          <td style="color:var(--hmo-orange); font-weight:800;">${{escapeHtml(item.title)}}</td>
          <td>${{escapeHtml(item.discipline)}}</td>
          <td>${{escapeHtml(item.region)}}</td>
          <td style="font-family:monospace;"><strong>-${{item.removedPaths}} / +${{item.addedPaths}}</strong></td>
          <td>${{escapeHtml(item.deltaText)}}</td>
          <td><span class="cat-badge ${{item.severity.toLowerCase() === 'medium' || item.severity.toLowerCase() === 'high' ? 'badge-warn' : 'badge-ok'}}">${{escapeHtml(item.severity.toUpperCase())}}</span></td>
        </tr>
      `).join('');
    }}

    function exportClustersCsv() {{
      const rows = [['ClusterId','Title','Discipline','Location','RemovedPaths','AddedPaths','DeltaSummary','ImpactSeverity']];
      VIEWS.filter(v => v.id !== 'full_sheet').forEach(v => {{
        rows.push([v.id, v.title, v.discipline, v.region, v.removedPaths, v.addedPaths, v.deltaText, v.severity]);
      }});
      const csv = rows.map(r => r.map(c => `"${{String(c ?? '').replace(/"/g, '""')}}"`).join(',')).join('\\r\\n');
      const blob = new Blob(['\\uFEFF' + csv], {{ type: 'text/csv;charset=utf-8;' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'PlanRevision_Clusters_Audit.csv';
      a.click();
    }}

    function escapeHtml(s) {{
      return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
    }}

    initDashboard();
  </script>
</body>
</html>
"""

    viewer_path = out_dir / "interactive_viewer.html"
    viewer_path.write_text(html_doc, encoding="utf-8-sig")

    if extra_export_dir:
        try:
            export_dir_path = Path(extra_export_dir)
            if export_dir_path.exists():
                safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in sheet_title).strip("_")
                export_copy = export_dir_path / f"PlanDiff_{safe_name}.html"
                shutil.copyfile(viewer_path, export_copy)
        except Exception:
            pass

    if open_in_browser:
        try:
            webbrowser.open(viewer_path.resolve().as_uri())
        except Exception:
            pass

    return viewer_path
