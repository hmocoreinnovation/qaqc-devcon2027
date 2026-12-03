"""Vector path and text block extraction from architectural PDFs using PyMuPDF."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pymupdf


@dataclass
class TextItem:
    """Represents an extracted word or text span with unrotated PDF coordinates."""

    text: str
    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1) in unrotated page coords
    block_no: int = 0
    line_no: int = 0
    word_no: int = 0

    def signature(self, precision: int = 1) -> Tuple[Any, ...]:
        """Return a spatial + content signature for exact/tolerant set diffing."""
        return (
            round(self.bbox[0], precision),
            round(self.bbox[1], precision),
            round(self.bbox[2], precision),
            round(self.bbox[3], precision),
            self.text.strip(),
        )


@dataclass
class VectorPathItem:
    """Represents a vector drawing path extracted from a PDF page."""

    bbox: Tuple[float, float, float, float]  # (x0, y0, x1, y1) in unrotated page coords
    item_count: int
    stroke_color: Optional[Tuple[float, ...]]
    fill_color: Optional[Tuple[float, ...]]
    line_width: float
    layer: str = ""
    path_types: Tuple[str, ...] = field(default_factory=tuple)

    def signature(self, precision: int = 1) -> Tuple[Any, ...]:
        """Return a quantized geometric signature for set diffing."""
        return (
            round(self.bbox[0], precision),
            round(self.bbox[1], precision),
            round(self.bbox[2], precision),
            round(self.bbox[3], precision),
            self.item_count,
            self.stroke_color,
            self.fill_color,
            round(self.line_width, 2),
            self.layer,
            self.path_types,
        )


@dataclass
class PageExtraction:
    """Container for all vector and text elements extracted from a single PDF page."""

    pdf_path: str
    page_number: int
    mediabox: Tuple[float, float, float, float]
    visual_rect: Tuple[float, float, float, float]
    rotation: int
    words: List[TextItem]
    drawings: List[VectorPathItem]

    @property
    def is_vector_pdf(self) -> bool:
        """Return True if the page contains selectable vector paths or text."""
        return len(self.drawings) > 0 or len(self.words) > 0


def _quantize_color(color: Optional[Tuple[float, ...]]) -> Optional[Tuple[float, ...]]:
    if not color:
        return None
    return tuple(round(float(c), 2) for c in color)


def extract_page_elements(pdf_path: str | Path, page_number: int = 0) -> PageExtraction:
    """Extract all selectable words and vector drawings from a PDF page."""
    path_str = str(pdf_path)
    doc = pymupdf.open(path_str)
    if page_number < 0 or page_number >= len(doc):
        doc.close()
        raise ValueError(f"Page number {page_number} out of range for {path_str} ({len(doc)} pages)")

    page = doc[page_number]
    mediabox = (float(page.mediabox.x0), float(page.mediabox.y0), float(page.mediabox.x1), float(page.mediabox.y1))
    visual_rect = (float(page.rect.x0), float(page.rect.y0), float(page.rect.x1), float(page.rect.y1))
    rotation = int(page.rotation)

    words: List[TextItem] = []
    for w in page.get_text("words"):
        # w = (x0, y0, x1, y1, "word", block_no, line_no, word_no)
        text_val = str(w[4]).strip()
        if not text_val:
            continue
        words.append(
            TextItem(
                text=text_val,
                bbox=(float(w[0]), float(w[1]), float(w[2]), float(w[3])),
                block_no=int(w[5]),
                line_no=int(w[6]),
                word_no=int(w[7]),
            )
        )

    drawings: List[VectorPathItem] = []
    for d in page.get_drawings():
        rect = d.get("rect")
        if rect is None:
            continue
        bbox = (float(rect.x0), float(rect.y0), float(rect.x1), float(rect.y1))
        items = d.get("items", [])
        path_types = tuple(str(it[0]) for it in items[:8])
        drawings.append(
            VectorPathItem(
                bbox=bbox,
                item_count=len(items),
                stroke_color=_quantize_color(d.get("color")),
                fill_color=_quantize_color(d.get("fill")),
                line_width=float(d.get("width") or 0.0),
                layer=str(d.get("layer") or ""),
                path_types=path_types,
            )
        )

    doc.close()
    return PageExtraction(
        pdf_path=path_str,
        page_number=page_number,
        mediabox=mediabox,
        visual_rect=visual_rect,
        rotation=rotation,
        words=words,
        drawings=drawings,
    )


def extract_context_text_in_bbox(
    pdf_path: str | Path,
    page_number: int,
    bbox: Tuple[float, float, float, float],
    padding: float = 25.0,
) -> List[str]:
    """Extract nearby text lines inside an expanded unrotated bounding box for context."""
    doc = pymupdf.open(str(pdf_path))
    page = doc[page_number]
    clip = pymupdf.Rect(
        bbox[0] - padding,
        bbox[1] - padding,
        bbox[2] + padding,
        bbox[3] + padding,
    )
    raw_text = page.get_text("text", clip=clip)
    doc.close()

    lines: List[str] = []
    seen = set()
    for line in raw_text.splitlines():
        cleaned = " ".join(line.split())
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            lines.append(cleaned)
    return lines
