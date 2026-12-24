# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Assemble rendered 16:9 slide PNGs into a GitHub-viewable PDF."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


PAGE_SIZE = (13.333333 * 72, 7.5 * 72)


def slide_number(path: Path) -> int:
    match = re.search(r"(\d+)$", path.stem)
    if match is None:
        raise ValueError(f"Slide filename has no numeric suffix: {path.name}")
    return int(match.group(1))


def build(slides_dir: Path, output: Path) -> None:
    slides = sorted(slides_dir.glob("slide-*.png"), key=slide_number)
    if not slides:
        raise FileNotFoundError(f"No slide PNGs found in {slides_dir}")

    output.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(output), pagesize=PAGE_SIZE, pageCompression=1)
    canvas.setTitle("From Order Flow to Execution — Capstone Presentation")
    canvas.setAuthor("Sajeev Jayaparagasam")
    canvas.setSubject("Quantitative research and trading capstone presentation")
    width, height = PAGE_SIZE
    for slide in slides:
        canvas.drawImage(ImageReader(str(slide)), 0, 0, width=width, height=height)
        canvas.showPage()
    canvas.save()
    print(f"Built {len(slides)}-page deck PDF: {output}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("slides_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.slides_dir.resolve(), args.output.resolve())


if __name__ == "__main__":
    main()
