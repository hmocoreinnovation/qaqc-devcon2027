"""Generate 100% synthetic, NDA-free vector architectural sample PDFs (Rev A & Rev B) for demo & testing."""

from __future__ import annotations

from pathlib import Path

import pymupdf


def _draw_double_wall(shape: pymupdf.Shape, x0: float, y0: float, x1: float, y1: float, thickness: float = 8.0) -> None:
    """Draw a clean architectural double-line wall rect."""
    if abs(y1 - y0) < 1.0:
        rect = pymupdf.Rect(min(x0, x1), y0 - thickness / 2.0, max(x0, x1), y0 + thickness / 2.0)
    else:
        rect = pymupdf.Rect(x0 - thickness / 2.0, min(y0, y1), x0 + thickness / 2.0, max(y0, y1))
    shape.draw_rect(rect)
    shape.finish(color=(0.12, 0.16, 0.22), fill=(0.92, 0.94, 0.96), width=1.1)


def _draw_door(shape: pymupdf.Shape, hx: float, hy: float, width: float, orientation: str = "east_south") -> None:
    """Draw a vector door leaf and 90-degree swing arc."""
    if orientation == "east_south":
        # Leaf vertical down, swing from east to south
        shape.draw_line((hx, hy), (hx, hy + width))
        shape.finish(color=(0.1, 0.1, 0.1), width=1.4)
        shape.draw_bezier((hx + width, hy), (hx + width, hy + width * 0.55), (hx + width * 0.55, hy + width), (hx, hy + width))
        shape.finish(color=(0.45, 0.5, 0.58), width=0.7, dashes="[3 2] 0")
    elif orientation == "north_east":
        shape.draw_line((hx, hy), (hx + width, hy))
        shape.finish(color=(0.1, 0.1, 0.1), width=1.4)
        shape.draw_bezier((hx, hy - width), (hx + width * 0.55, hy - width), (hx + width, hy - width * 0.55), (hx + width, hy))
        shape.finish(color=(0.45, 0.5, 0.58), width=0.7, dashes="[3 2] 0")


def _draw_dim_h(page: pymupdf.Page, shape: pymupdf.Shape, x0: float, x1: float, y: float, label: str) -> None:
    """Draw a horizontal architectural dimension line with ticks and centered text."""
    shape.draw_line((x0, y), (x1, y))
    shape.draw_line((x0, y - 6), (x0, y + 6))
    shape.draw_line((x1, y - 6), (x1, y + 6))
    # 45-degree architectural ticks
    shape.draw_line((x0 - 4, y + 4), (x0 + 4, y - 4))
    shape.draw_line((x1 - 4, y + 4), (x1 + 4, y - 4))
    shape.finish(color=(0.2, 0.25, 0.32), width=0.75)
    mid_x = (x0 + x1) / 2.0
    page.insert_text((mid_x - len(label) * 2.7, y - 5), label, fontsize=8.5, fontname="helv", color=(0.1, 0.15, 0.22))


def _draw_dim_v(page: pymupdf.Page, shape: pymupdf.Shape, x: float, y0: float, y1: float, label: str) -> None:
    """Draw a vertical architectural dimension line with ticks and label."""
    shape.draw_line((x, y0), (x, y1))
    shape.draw_line((x - 6, y0), (x + 6, y0))
    shape.draw_line((x - 6, y1), (x + 6, y1))
    shape.draw_line((x - 4, y0 + 4), (x + 4, y0 - 4))
    shape.draw_line((x - 4, y1 + 4), (x + 4, y1 - 4))
    shape.finish(color=(0.2, 0.25, 0.32), width=0.75)
    mid_y = (y0 + y1) / 2.0
    page.insert_text((x + 6, mid_y + 3), label, fontsize=8.5, fontname="helv", color=(0.1, 0.15, 0.22))


def _build_plan_pdf(output_path: Path, revision: str) -> None:
    """
    Create a 1224 x 792 pt (17" x 11" ANSI B Landscape) vector architectural floor plan.
    `revision` is either "A" (Baseline) or "B" (Revised).
    """
    doc = pymupdf.open()
    page = doc.new_page(width=1224, height=792)
    shape = page.new_shape()

    # Outer sheet border & title block frame
    shape.draw_rect(pymupdf.Rect(28, 28, 1196, 764))
    shape.finish(color=(0.08, 0.12, 0.18), width=1.8)
    shape.draw_line((955, 28), (955, 764))
    shape.finish(color=(0.08, 0.12, 0.18), width=1.5)

    # Structural Grid Lines (Columns 1, 2, 3 and Rows A, B, C)
    col_xs = [("1", 160.0), ("2", 490.0), ("3", 820.0)]
    row_ys = [("A", 145.0), ("B", 395.0), ("C", 645.0)]

    for label, gx in col_xs:
        shape.draw_line((gx, 78), (gx, 705))
        shape.finish(color=(0.62, 0.68, 0.75), width=0.55, dashes="[8 4 2 4] 0")
        shape.draw_circle((gx, 64), 13)
        shape.finish(color=(0.15, 0.2, 0.28), fill=(1, 1, 1), width=1.0)
        page.insert_text((gx - 3.2, 68), label, fontsize=10, fontname="hebo", color=(0.15, 0.2, 0.28))

    for label, gy in row_ys:
        shape.draw_line((95, gy), (885, gy))
        shape.finish(color=(0.62, 0.68, 0.75), width=0.55, dashes="[8 4 2 4] 0")
        shape.draw_circle((80, gy), 13)
        shape.finish(color=(0.15, 0.2, 0.28), fill=(1, 1, 1), width=1.0)
        page.insert_text((76.5, gy + 3.8), label, fontsize=10, fontname="hebo", color=(0.15, 0.2, 0.28))

    # Exterior Perimeter Double Walls (160, 145) -> (820, 645)
    _draw_double_wall(shape, 160, 145, 820, 145, thickness=10)  # North wall
    _draw_double_wall(shape, 160, 645, 820, 645, thickness=10)  # South wall
    _draw_double_wall(shape, 160, 145, 160, 645, thickness=10)  # West wall
    _draw_double_wall(shape, 820, 145, 820, 645, thickness=10)  # East wall

    # Horizontal Mid Partition along Grid B (160 -> 820 at y=395)
    _draw_double_wall(shape, 160, 395, 820, 395, thickness=7)

    # CHANGE 1 (Rev A vs Rev B): Vertical partition for AI Compute & Server Room (Room 102)
    # In Rev A, partition is at x = 560. In Rev B, shifted east to x = 625 to expand Lab 101 / adjust Server Room!
    server_wall_x = 560.0 if revision == "A" else 625.0
    _draw_double_wall(shape, server_wall_x, 145, server_wall_x, 395, thickness=7)

    # Lower partition separating Collaboration Lounge (103) and Acoustic Pod (104) at x = 490
    _draw_double_wall(shape, 490, 395, 490, 645, thickness=7)

    # Structural Steel Columns at Grid Intersections
    for _, gx in col_xs:
        for _, gy in row_ys:
            shape.draw_rect(pymupdf.Rect(gx - 7, gy - 7, gx + 7, gy + 7))
            shape.finish(color=(0.08, 0.1, 0.14), fill=(0.25, 0.3, 0.38), width=1.0)

    # Doors
    _draw_door(shape, 220, 395, 36, "east_south")
    _draw_door(shape, server_wall_x, 290, 34, "north_east")
    _draw_door(shape, 535, 395, 36, "east_south")

    # CHANGE 2 (Rev B only): New Secondary Egress Door on East Wall of Acoustic Meeting Pod (104)
    if revision == "B":
        _draw_door(shape, 820, 520, 38, "north_east")
        page.insert_text((748, 515), "NEW EGRESS", fontsize=7.5, fontname="hebo", color=(0.12, 0.16, 0.22))
        page.insert_text((748, 525), "DOOR D-104B", fontsize=7.5, fontname="helv", color=(0.2, 0.25, 0.32))

    # Workstations in Innovation Lab (Room 101)
    for wx in (215, 310, 405):
        for wy in (200, 275):
            shape.draw_rect(pymupdf.Rect(wx, wy, wx + 65, wy + 34))
            shape.finish(color=(0.35, 0.42, 0.5), fill=(0.98, 0.99, 1.0), width=0.8)

    # Server Racks in Room 102
    rack_x = 605 if revision == "A" else 665
    for ry in (180, 225, 270):
        shape.draw_rect(pymupdf.Rect(rack_x, ry, rack_x + 95, ry + 28))
        shape.finish(color=(0.2, 0.26, 0.34), fill=(0.93, 0.95, 0.98), width=0.9)

    # Conference Table in Acoustic Meeting Pod (Room 104)
    shape.draw_rect(pymupdf.Rect(585, 475, 735, 555))
    shape.finish(color=(0.35, 0.42, 0.5), fill=(0.98, 0.99, 1.0), width=0.9)

    # Room Tags
    rooms = [
        (330, 350, "INNOVATION LAB", "101"),
        (rack_x + 10, 345, "AI SERVER ROOM", "102"),
        (275, 515, "COLLAB LOUNGE", "103"),
        (615, 605, "MEETING POD", "104"),
    ]
    for rx, ry, rname, rnum in rooms:
        page.insert_text((rx, ry), rname, fontsize=9, fontname="hebo", color=(0.15, 0.2, 0.28))
        shape.draw_rect(pymupdf.Rect(rx + 18, ry + 6, rx + 52, ry + 21))
        shape.finish(color=(0.2, 0.25, 0.32), width=0.8)
        page.insert_text((rx + 26, ry + 17), rnum, fontsize=8.5, fontname="helv", color=(0.15, 0.2, 0.28))

    # Overall Dimensions
    _draw_dim_h(page, shape, 160, 490, 112, "10.00 m (32'-10\")")
    _draw_dim_h(page, shape, 490, 820, 112, "10.00 m (32'-10\")")
    _draw_dim_v(page, shape, 855, 145, 395, "7.60 m")
    _draw_dim_v(page, shape, 855, 395, 645, "7.60 m")

    # Dynamic interior dimension reflecting CHANGE 1
    if revision == "A":
        _draw_dim_h(page, shape, 160, 560, 172, "12.20 m")
        _draw_dim_h(page, shape, 560, 820, 172, "7.80 m")
    else:
        _draw_dim_h(page, shape, 160, 625, 172, "14.15 m")
        _draw_dim_h(page, shape, 625, 820, 172, "5.85 m")

    # CHANGE 3 (Rev B only): Added West Perimeter Structural Offset Dimension
    if revision == "B":
        _draw_dim_v(page, shape, 132, 145, 200, "1.68 m (5'-6\")")

    # Bottom Sheet Title Callout
    page.insert_text((160, 718), "ARCHITECTURAL FLOOR PLAN — CORE INNOVATION LAB (DEMO)", fontsize=12, fontname="hebo", color=(0.08, 0.12, 0.18))
    page.insert_text((160, 733), "SYNTHETIC NDA-FREE VECTOR SAMPLE · SCALE 1:100", fontsize=8.5, fontname="helv", color=(0.35, 0.42, 0.5))

    # ==================== RIGHT-SIDE ARCHITECTURAL TITLE BLOCK ====================
    page.insert_text((972, 62), "CORE INNOVATION", fontsize=14, fontname="hebo", color=(0.90, 0.35, 0.15))
    page.insert_text((972, 78), "QA/QC DEVCON 2027 DEMO SUITE", fontsize=8.5, fontname="hebo", color=(0.15, 0.2, 0.28))
    shape.draw_line((955, 95), (1196, 95))
    shape.finish(color=(0.15, 0.2, 0.28), width=1.0)

    # General Notes
    page.insert_text((972, 115), "GENERAL NOTES:", fontsize=8.5, fontname="hebo", color=(0.12, 0.16, 0.22))
    notes = [
        "1. Synthetic vector plan for public demo.",
        "2. Contains zero confidential/NDA data.",
        "3. All dimensions in meters and ft-in.",
        "4. Verify partition offsets prior to fab.",
    ]
    for idx, n in enumerate(notes):
        page.insert_text((972, 132 + idx * 14), n, fontsize=7.5, fontname="helv", color=(0.28, 0.33, 0.4))

    shape.draw_line((955, 205), (1196, 205))
    shape.finish(color=(0.15, 0.2, 0.28), width=1.0)

    # Room Area Schedule Table
    page.insert_text((972, 224), "ROOM AREA SCHEDULE", fontsize=8.5, fontname="hebo", color=(0.12, 0.16, 0.22))
    sched_rows = [
        ("101", "INNOVATION LAB", "92.7 m2" if revision == "A" else "107.5 m2"),
        ("102", "AI SERVER ROOM", "59.3 m2" if revision == "A" else "44.5 m2"),
        ("103", "COLLAB LOUNGE", "76.0 m2"),
        ("104", "MEETING POD", "76.0 m2"),
    ]
    for r_idx, (rno, rnm, rarea) in enumerate(sched_rows):
        ry = 244 + r_idx * 18
        shape.draw_line((970, ry + 5), (1182, ry + 5))
        shape.finish(color=(0.8, 0.84, 0.88), width=0.5)
        page.insert_text((972, ry), rno, fontsize=7.5, fontname="hebo", color=(0.15, 0.2, 0.28))
        page.insert_text((998, ry), rnm, fontsize=7.5, fontname="helv", color=(0.2, 0.25, 0.32))
        page.insert_text((1135, ry), rarea, fontsize=7.5, fontname="helv", color=(0.15, 0.2, 0.28))

    # CHANGE 4: Revision Schedule Table
    shape.draw_line((955, 345), (1196, 345))
    shape.finish(color=(0.15, 0.2, 0.28), width=1.0)
    page.insert_text((972, 364), "REVISION SCHEDULE", fontsize=8.5, fontname="hebo", color=(0.12, 0.16, 0.22))
    page.insert_text((972, 382), "REV     DATE            DESCRIPTION", fontsize=7.5, fontname="hebo", color=(0.3, 0.35, 0.42))
    shape.draw_line((970, 387), (1182, 387))
    shape.finish(color=(0.2, 0.25, 0.32), width=0.8)

    page.insert_text((975, 402), "A       10/01/2027     SCHEMATIC BASELINE", fontsize=7.5, fontname="helv", color=(0.15, 0.2, 0.28))
    if revision == "B":
        page.insert_text((975, 418), "B       15/02/2027     ISSUED FOR CONSTRUCTION", fontsize=7.5, fontname="hebo", color=(0.12, 0.16, 0.22))

    # Project & Sheet Number Box at Bottom Right
    shape.draw_line((955, 595), (1196, 595))
    shape.finish(color=(0.15, 0.2, 0.28), width=1.2)
    page.insert_text((972, 615), "PROJECT:", fontsize=7.5, fontname="hebo", color=(0.4, 0.45, 0.52))
    page.insert_text((972, 632), "DEVCON 2027 — QA/QC AI PLAN SCAN", fontsize=9.5, fontname="hebo", color=(0.1, 0.14, 0.2))

    shape.draw_line((955, 655), (1196, 655))
    shape.finish(color=(0.15, 0.2, 0.28), width=1.2)
    page.insert_text((972, 674), "SHEET NO.", fontsize=7.5, fontname="hebo", color=(0.4, 0.45, 0.52))
    page.insert_text((972, 706), "A-101", fontsize=22, fontname="hebo", color=(0.08, 0.12, 0.18))

    shape.draw_line((1095, 655), (1095, 764))
    shape.finish(color=(0.15, 0.2, 0.28), width=1.2)
    page.insert_text((1108, 674), "CURRENT REV.", fontsize=7.5, fontname="hebo", color=(0.4, 0.45, 0.52))
    page.insert_text((1134, 725), revision, fontsize=28, fontname="hebo", color=(0.08, 0.12, 0.18))

    shape.commit()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    doc.close()


def generate_samples(samples_dir: str | Path = "samples") -> tuple[Path, Path]:
    out = Path(samples_dir)
    rev_a = out / "DevCon2027_Lab_Plan_RevA.pdf"
    rev_b = out / "DevCon2027_Lab_Plan_RevB.pdf"
    _build_plan_pdf(rev_a, "A")
    _build_plan_pdf(rev_b, "B")
    return rev_a, rev_b


if __name__ == "__main__":
    a, b = generate_samples()
    print(f"Generated synthetic NDA-free vector PDFs:\n  - {a}\n  - {b}")
