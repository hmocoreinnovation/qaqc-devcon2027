"""Spatial diffing, noise filtering, and bounding-box clustering for vector PDF plans."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Tuple

import pymupdf

from src.extractor import PageExtraction, TextItem, VectorPathItem, extract_context_text_in_bbox

BBox = Tuple[float, float, float, float]


@dataclass
class DiffCluster:
    """A spatially grouped cluster of vector and/or text modifications."""

    cluster_id: str
    bbox_unrotated: BBox  # (x0, y0, x1, y1) in unrotated page space (used by PyMuPDF clip)
    bbox_visual: BBox  # (x0, y0, x1, y1) in visual/rotated page space
    crop_bbox_unrotated: BBox  # Expanded bbox with context padding for high-DPI rendering
    crop_bbox_visual: BBox
    change_category: str  # "text_only", "geometry_only", or "geometry_and_text"
    region_hint: str  # e.g. "Title Block / Revision Table" or "Main Drawing Area"
    added_words: List[str] = field(default_factory=list)
    removed_words: List[str] = field(default_factory=list)
    added_word_bboxes: List[BBox] = field(default_factory=list)
    removed_word_bboxes: List[BBox] = field(default_factory=list)
    added_drawings_count: int = 0
    removed_drawings_count: int = 0
    added_drawing_bboxes: List[BBox] = field(default_factory=list)
    removed_drawing_bboxes: List[BBox] = field(default_factory=list)
    context_text_before: List[str] = field(default_factory=list)
    context_text_after: List[str] = field(default_factory=list)
    before_image_path: str = ""
    after_image_path: str = ""
    overlay_image_path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DiffResult:
    """Summary and detailed clusters from comparing two PDF pages."""

    old_pdf: str
    new_pdf: str
    old_page: int
    new_page: int
    page_width_pts: float
    page_height_pts: float
    rotation: int
    total_old_drawings: int
    total_new_drawings: int
    total_old_words: int
    total_new_words: int
    added_drawings_count: int
    removed_drawings_count: int
    added_words_count: int
    removed_words_count: int
    clusters: List[DiffCluster]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "old_pdf": self.old_pdf,
            "new_pdf": self.new_pdf,
            "old_page": self.old_page,
            "new_page": self.new_page,
            "page_width_pts": self.page_width_pts,
            "page_height_pts": self.page_height_pts,
            "rotation": self.rotation,
            "summary": {
                "total_old_drawings": self.total_old_drawings,
                "total_new_drawings": self.total_new_drawings,
                "total_old_words": self.total_old_words,
                "total_new_words": self.total_new_words,
                "added_drawings_count": self.added_drawings_count,
                "removed_drawings_count": self.removed_drawings_count,
                "added_words_count": self.added_words_count,
                "removed_words_count": self.removed_words_count,
                "clusters_count": len(self.clusters),
            },
            "clusters": [c.to_dict() for c in self.clusters],
        }


def _union_bbox(b1: BBox, b2: BBox) -> BBox:
    return (
        min(b1[0], b2[0]),
        min(b1[1], b2[1]),
        max(b1[2], b2[2]),
        max(b1[3], b2[3]),
    )


def _boxes_within_distance(b1: BBox, b2: BBox, distance: float) -> bool:
    """Return True if two 2D bounding boxes overlap when expanded by `distance`."""
    return not (
        (b1[2] + distance) < b2[0]
        or (b2[2] + distance) < b1[0]
        or (b1[3] + distance) < b2[1]
        or (b2[3] + distance) < b1[1]
    )


def _transform_bbox_to_visual(
    bbox: BBox,
    pdf_path: str,
    page_number: int,
) -> BBox:
    """Convert an unrotated page bbox to visual (rotated) page coordinates."""
    doc = pymupdf.open(pdf_path)
    page = doc[page_number]
    rect = pymupdf.Rect(bbox) * page.rotation_matrix
    doc.close()
    return (round(float(rect.x0), 2), round(float(rect.y0), 2), round(float(rect.x1), 2), round(float(rect.y1), 2))


def _clamp_and_pad_bbox(
    bbox: BBox,
    mediabox: BBox,
    padding: float = 55.0,
    min_size: float = 140.0,
) -> BBox:
    """Pad a cluster bbox with architectural context and ensure a minimum crop dimension."""
    x0, y0, x1, y1 = bbox
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    w = max((x1 - x0) + 2.0 * padding, min_size)
    h = max((y1 - y0) + 2.0 * padding, min_size)

    nx0 = max(mediabox[0], cx - w / 2.0)
    ny0 = max(mediabox[1], cy - h / 2.0)
    nx1 = min(mediabox[2], cx + w / 2.0)
    ny1 = min(mediabox[3], cy + h / 2.0)
    return (round(nx0, 2), round(ny0, 2), round(nx1, 2), round(ny1, 2))


def _classify_region(visual_bbox: BBox, visual_rect: BBox) -> str:
    """Provide a human-readable architectural sheet location hint from visual coordinates."""
    vx0, vy0, vx1, vy1 = visual_bbox
    pw = visual_rect[2] - visual_rect[0]
    ph = visual_rect[3] - visual_rect[1]
    cx = (vx0 + vx1) / 2.0
    cy = (vy0 + vy1) / 2.0

    # Rightmost strip (~85%+ of sheet width) on landscape architectural sheets is the title block
    if cx > pw * 0.85:
        if cy > ph * 0.80:
            return "Title Block (Bottom-Right Sheet Number / Revision Box)"
        if cy > ph * 0.45:
            return "Title Block (Revision Schedule / Issue Table)"
        return "Title Block (Right Border)"

    horiz = "Left" if cx < pw * 0.42 else ("Center" if cx < pw * 0.70 else "Right")
    vert = "Upper" if cy < ph * 0.45 else ("Middle" if cy < ph * 0.72 else "Lower")
    return f"Drawing Area ({vert}-{horiz} Quadrant)"


def compute_page_diff(
    old_ext: PageExtraction,
    new_ext: PageExtraction,
    cluster_distance: float = 40.0,
    crop_padding: float = 60.0,
    precision: int = 1,
) -> DiffResult:
    """
    Compare extracted text and vector paths between two PDF pages, filter unchanged elements,
    and cluster changed primitives into spatial bounding boxes.
    """
    old_word_map: Dict[Tuple[Any, ...], TextItem] = {}
    for w in old_ext.words:
        old_word_map[w.signature(precision=precision)] = w

    new_word_map: Dict[Tuple[Any, ...], TextItem] = {}
    for w in new_ext.words:
        new_word_map[w.signature(precision=precision)] = w

    removed_word_sigs = set(old_word_map.keys()) - set(new_word_map.keys())
    added_word_sigs = set(new_word_map.keys()) - set(old_word_map.keys())

    removed_words = [old_word_map[s] for s in removed_word_sigs]
    added_words = [new_word_map[s] for s in added_word_sigs]

    old_draw_map: Dict[Tuple[Any, ...], List[VectorPathItem]] = {}
    for d in old_ext.drawings:
        old_draw_map.setdefault(d.signature(precision=precision), []).append(d)

    new_draw_map: Dict[Tuple[Any, ...], List[VectorPathItem]] = {}
    for d in new_ext.drawings:
        new_draw_map.setdefault(d.signature(precision=precision), []).append(d)

    removed_drawings: List[VectorPathItem] = []
    for sig, items in old_draw_map.items():
        if sig not in new_draw_map:
            removed_drawings.extend(items)

    added_drawings: List[VectorPathItem] = []
    for sig, items in new_draw_map.items():
        if sig not in old_draw_map:
            added_drawings.extend(items)

    # Collect all atomic change records for spatial clustering
    # Each record: (bbox, kind, item)
    atomic_changes: List[Tuple[BBox, str, Any]] = []
    for w in removed_words:
        atomic_changes.append((w.bbox, "removed_word", w))
    for w in added_words:
        atomic_changes.append((w.bbox, "added_word", w))
    for d in removed_drawings:
        atomic_changes.append((d.bbox, "removed_draw", d))
    for d in added_drawings:
        atomic_changes.append((d.bbox, "added_draw", d))

    # Agglomerative spatial clustering of bounding boxes within `cluster_distance` points
    groups: List[Dict[str, Any]] = []
    for bbox, kind, item in atomic_changes:
        groups.append({"bbox": bbox, "items": [(bbox, kind, item)]})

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

    # Sort clusters deterministically by visual position (top-to-bottom, left-to-right)
    clusters: List[DiffCluster] = []
    preliminary: List[Tuple[BBox, BBox, List[Tuple[BBox, str, Any]]]] = []
    for g in groups:
        ubbox = tuple(round(v, 2) for v in g["bbox"])
        vbbox = _transform_bbox_to_visual(ubbox, new_ext.pdf_path, new_ext.page_number)
        preliminary.append((vbbox, ubbox, g["items"]))

    preliminary.sort(key=lambda x: (round(x[0][1] / 100.0), x[0][0]))

    for idx, (vbbox, ubbox, items) in enumerate(preliminary, start=1):
        cid = f"cluster_{idx:02d}"
        c_added_words: List[TextItem] = []
        c_removed_words: List[TextItem] = []
        c_added_draws: List[VectorPathItem] = []
        c_removed_draws: List[VectorPathItem] = []

        for _, kind, obj in items:
            if kind == "added_word":
                c_added_words.append(obj)
            elif kind == "removed_word":
                c_removed_words.append(obj)
            elif kind == "added_draw":
                c_added_draws.append(obj)
            elif kind == "removed_draw":
                c_removed_draws.append(obj)

        # Sort words in reading order
        c_added_words.sort(key=lambda w: (round(w.bbox[0], 1), round(w.bbox[1], 1)))
        c_removed_words.sort(key=lambda w: (round(w.bbox[0], 1), round(w.bbox[1], 1)))

        has_text = bool(c_added_words or c_removed_words)
        has_geom = bool(c_added_draws or c_removed_draws)
        if has_text and has_geom:
            category = "geometry_and_text"
        elif has_text:
            category = "text_only"
        else:
            category = "geometry_only"

        crop_unrot = _clamp_and_pad_bbox(ubbox, new_ext.mediabox, padding=crop_padding)
        crop_vis = _clamp_and_pad_bbox(vbbox, new_ext.visual_rect, padding=crop_padding)

        ctx_before = extract_context_text_in_bbox(
            old_ext.pdf_path, old_ext.page_number, ubbox, padding=35.0
        )
        ctx_after = extract_context_text_in_bbox(
            new_ext.pdf_path, new_ext.page_number, ubbox, padding=35.0
        )

        clusters.append(
            DiffCluster(
                cluster_id=cid,
                bbox_unrotated=ubbox,
                bbox_visual=vbbox,
                crop_bbox_unrotated=crop_unrot,
                crop_bbox_visual=crop_vis,
                change_category=category,
                region_hint=_classify_region(vbbox, new_ext.visual_rect),
                added_words=[w.text for w in c_added_words],
                removed_words=[w.text for w in c_removed_words],
                added_word_bboxes=[
                    tuple(round(v, 2) for v in w.bbox) for w in c_added_words
                ],
                removed_word_bboxes=[
                    tuple(round(v, 2) for v in w.bbox) for w in c_removed_words
                ],
                added_drawings_count=len(c_added_draws),
                removed_drawings_count=len(c_removed_draws),
                added_drawing_bboxes=[
                    tuple(round(v, 2) for v in d.bbox) for d in c_added_draws
                ],
                removed_drawing_bboxes=[
                    tuple(round(v, 2) for v in d.bbox) for d in c_removed_draws
                ],
                context_text_before=ctx_before,
                context_text_after=ctx_after,
            )
        )

    return DiffResult(
        old_pdf=old_ext.pdf_path,
        new_pdf=new_ext.pdf_path,
        old_page=old_ext.page_number,
        new_page=new_ext.page_number,
        page_width_pts=round(new_ext.visual_rect[2] - new_ext.visual_rect[0], 2),
        page_height_pts=round(new_ext.visual_rect[3] - new_ext.visual_rect[1], 2),
        rotation=new_ext.rotation,
        total_old_drawings=len(old_ext.drawings),
        total_new_drawings=len(new_ext.drawings),
        total_old_words=len(old_ext.words),
        total_new_words=len(new_ext.words),
        added_drawings_count=len(added_drawings),
        removed_drawings_count=len(removed_drawings),
        added_words_count=len(added_words),
        removed_words_count=len(removed_words),
        clusters=clusters,
    )
