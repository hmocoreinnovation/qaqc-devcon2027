"""High-DPI cropping and visual diff overlay generation for detected change clusters."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np
import pymupdf
from PIL import Image, ImageChops, ImageDraw

from src.differ import BBox, DiffCluster, DiffResult


def _pixmap_to_pil(pix: pymupdf.Pixmap) -> Image.Image:
    """Convert a PyMuPDF RGB pixmap into a Pillow Image."""
    mode = "RGBA" if pix.alpha else "RGB"
    img = Image.frombytes(mode, (pix.width, pix.height), pix.samples)
    if mode == "RGBA":
        img = img.convert("RGB")
    return img


def _build_visual_diff_overlay(
    before_img: Image.Image,
    after_img: Image.Image,
) -> Image.Image:
    """
    Create a clear visual comparison overlay highlighting removed pixels in red,
    added pixels in green/cyan, and unchanged background lines in light gray.
    """
    if before_img.size != after_img.size:
        after_img = after_img.resize(before_img.size, Image.Resampling.LANCZOS)

    b_arr = np.asarray(before_img.convert("L"), dtype=np.int16)
    a_arr = np.asarray(after_img.convert("L"), dtype=np.int16)

    # Architectural plans have dark ink (low values) on white background (high values ~255)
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

    return Image.fromarray(out, mode="RGB")


def render_cluster_crops(
    diff_result: DiffResult,
    crops_dir: str | Path,
    dpi: int = 300,
) -> Tuple[str, int]:
    """
    Render high-DPI before, after, and diff-overlay PNG crops for each detected cluster,
    plus a full-sheet overview map with annotated cluster bounding boxes.
    """
    out_dir = Path(crops_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    old_doc = pymupdf.open(diff_result.old_pdf)
    new_doc = pymupdf.open(diff_result.new_pdf)
    old_page = old_doc[diff_result.old_page]
    new_page = new_doc[diff_result.new_page]

    rendered_count = 0
    for cluster in diff_result.clusters:
        clip_rect = pymupdf.Rect(cluster.crop_bbox_visual)

        pix_before = old_page.get_pixmap(dpi=dpi, clip=clip_rect, alpha=False)
        pix_after = new_page.get_pixmap(dpi=dpi, clip=clip_rect, alpha=False)

        img_before = _pixmap_to_pil(pix_before)
        img_after = _pixmap_to_pil(pix_after)
        img_overlay = _build_visual_diff_overlay(img_before, img_after)

        before_path = out_dir / f"{cluster.cluster_id}_before.png"
        after_path = out_dir / f"{cluster.cluster_id}_after.png"
        overlay_path = out_dir / f"{cluster.cluster_id}_diff_overlay.png"

        img_before.save(before_path, format="PNG")
        img_after.save(after_path, format="PNG")
        img_overlay.save(overlay_path, format="PNG")

        cluster.before_image_path = before_path.as_posix()
        cluster.after_image_path = after_path.as_posix()
        cluster.overlay_image_path = overlay_path.as_posix()
        rendered_count += 1

    # Render full-sheet before, after, diff overlay, and annotated overview map at 150 DPI
    overview_dpi = 150
    scale = overview_dpi / 72.0
    full_old_pix = old_page.get_pixmap(dpi=overview_dpi, alpha=False)
    full_new_pix = new_page.get_pixmap(dpi=overview_dpi, alpha=False)

    full_old_img = _pixmap_to_pil(full_old_pix)
    full_new_img = _pixmap_to_pil(full_new_pix)
    full_overlay_img = _build_visual_diff_overlay(full_old_img, full_new_img)

    full_before_path = out_dir / "full_sheet_before.png"
    full_after_path = out_dir / "full_sheet_after.png"
    full_overlay_path = out_dir / "full_sheet_diff_overlay.png"

    full_old_img.save(full_before_path, format="PNG")
    full_new_img.save(full_after_path, format="PNG")
    full_overlay_img.save(full_overlay_path, format="PNG")

    overview_img = full_new_img.copy()
    draw = ImageDraw.Draw(overview_img)

    for cluster in diff_result.clusters:
        vx0, vy0, vx1, vy1 = cluster.crop_bbox_visual
        px0, py0, px1, py1 = vx0 * scale, vy0 * scale, vx1 * scale, vy1 * scale
        draw.rectangle([px0, py0, px1, py1], outline=(229, 89, 39), width=4)
        label_bg = [px0, max(0.0, py0 - 22.0), px0 + 95.0, py0]
        draw.rectangle(label_bg, fill=(229, 89, 39))
        draw.text((px0 + 5.0, max(0.0, py0 - 19.0)), cluster.cluster_id.upper(), fill=(255, 255, 255))

    overview_path = out_dir / "overview_diff_map.png"
    overview_img.save(overview_path, format="PNG")

    old_doc.close()
    new_doc.close()

    return overview_path.as_posix(), rendered_count
