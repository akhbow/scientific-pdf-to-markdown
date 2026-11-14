#!/usr/bin/env python3
"""Convert scientific PDF papers to Markdown, extracting figures to an asset folder.

Output layout (per paper):
    <output_dir>/<stem>.md
    <output_dir>/<stem>_images/<image files>

Engines:
    pymupdf  fast, layout-aware (pymupdf4llm); default
    marker   deep-learning pipeline (marker-pdf): LaTeX math, OCR, complex tables
    auto     pymupdf; falls back to marker when the PDF looks scanned (almost no
             text layer) or when --deep is given

Examples:
    python pdf_to_markdown.py -i all_papers/paper.pdf
    python pdf_to_markdown.py -i all_papers -o markdown_papers -e marker
    python pdf_to_markdown.py -i all_papers -e auto --deep --overwrite
"""
from __future__ import annotations

import argparse
import logging
import os
import re
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import quote

# Must be set before torch initialises CUDA; reduces fragmentation OOMs on 8GB GPUs.
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

log = logging.getLogger("pdf_to_markdown")

IMAGE_DPI = 300
MIN_CHARS_PER_PAGE = 100  # below this average, a PDF is treated as scanned
# A real caption has a delimiter after the number ("Figure 1:", "Fig. 1.", "FIGURE 1 -"),
# which keeps body sentences such as "Figure 1 shows ..." from matching.
CAPTION_RE = re.compile(
    r"^\W*(?:\*\*|__)?\s*(fig(?:ure)?\.?\s*\d+[a-z]?\s*[:.\-\u2013\u2014](?!\d).*)$", re.I
)
# Image link whose target may contain spaces and balanced (one-level) parentheses.
IMG_LINK_RE = re.compile(r"!\[([^\]]*)\]\(((?:[^()\n]|\([^()\n]*\))+)\)")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def collect_pdfs(src: Path) -> list[Path]:
    if src.is_file():
        if src.suffix.lower() != ".pdf":
            raise ValueError(f"Not a PDF file: {src}")
        return [src]
    if src.is_dir():
        return sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
    raise FileNotFoundError(f"Input path not found: {src}")


def _clean_caption(text: str, limit: int = 160) -> str:
    text = re.sub(r"[*_`\[\]]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].rstrip()


def link_images(md: str, rel_dir: str, strip_prefix: str = "") -> str:
    """Rewrite every image link (and only image links) to a percent-encoded path
    relative to the .md file, with a meaningful alt text (the nearest 'Fig. N'
    caption, else the file name). `strip_prefix` is removed from file names."""
    lines = md.split("\n")

    def nearby_caption(idx: int) -> str | None:
        # Captions normally follow the figure; scan a few non-empty lines forward
        # (stopping at the next image), then a few backwards.
        for rng in (range(idx + 1, min(idx + 6, len(lines))), range(idx - 1, max(idx - 4, -1), -1)):
            for j in rng:
                s = lines[j].strip()
                if not s:
                    continue
                if IMG_LINK_RE.search(s):
                    break
                m = CAPTION_RE.match(s)
                if m:
                    return _clean_caption(m.group(1))
        return None

    for i, line in enumerate(lines):
        if not IMG_LINK_RE.search(line):
            continue

        def repl(m: re.Match) -> str:
            alt, target = m.group(1), m.group(2).strip().strip("<>")
            name = Path(target.replace("\\", "/")).name
            if strip_prefix and name.startswith(strip_prefix):
                name = name[len(strip_prefix):]
            if not alt.strip():
                alt = nearby_caption(i) or Path(name).stem
            return f"![{alt}]({quote(rel_dir)}/{quote(name)})"

        lines[i] = IMG_LINK_RE.sub(repl, line)
    return "\n".join(lines)


def remove_if_empty(img_dir: Path) -> None:
    if img_dir.is_dir() and not any(img_dir.iterdir()):
        img_dir.rmdir()


# --------------------------------------------------------------------------- #
# Engines
# --------------------------------------------------------------------------- #
def convert_pymupdf(pdf: Path, img_dir: Path) -> tuple[str, bool]:
    """Return (markdown, looks_scanned)."""
    import pymupdf
    import pymupdf4llm

    img_dir.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf) as doc:
        n_pages = max(len(doc), 1)
        text_chars = sum(len(p.get_text("text").strip()) for p in doc)
    md = pymupdf4llm.to_markdown(
        str(pdf),
        write_images=True,
        image_path=str(img_dir),
        image_format="png",
        dpi=IMAGE_DPI,
    )
    # pymupdf4llm names files "<pdf name>-<page>-<n>.png"; drop the redundant prefix
    # from the files here and from the link targets later (see link_images).
    prefix = f"{pdf.name}-"
    for f in list(img_dir.iterdir()):
        if f.name.startswith(prefix):
            f.rename(img_dir / f.name[len(prefix):])
    return md, (text_chars / n_pages) < MIN_CHARS_PER_PAGE


_MARKER_CONVERTER = None


def _marker_converter():
    global _MARKER_CONVERTER
    if _MARKER_CONVERTER is None:
        from marker.converters.pdf import PdfConverter
        from marker.models import create_model_dict

        log.info("Loading marker models (first use only)...")
        _MARKER_CONVERTER = PdfConverter(
            artifact_dict=create_model_dict(),
            config={
                "output_format": "markdown",
                "paginate_output": False,
                "recognition_batch_size": 16,  # smaller batches avoid CUDA OOM on 8GB GPUs
            },
        )
    return _MARKER_CONVERTER


def convert_marker(pdf: Path, img_dir: Path) -> str:
    from marker.output import text_from_rendered

    rendered = _marker_converter()(str(pdf))
    md, _meta, images = text_from_rendered(rendered)
    if images:
        img_dir.mkdir(parents=True, exist_ok=True)
        for name, img in images.items():
            img.save(img_dir / Path(name).name)
    return md


def convert_one(pdf: Path, img_dir: Path, engine: str, deep: bool) -> tuple[str, str]:
    """Return (markdown, engine_actually_used)."""
    if engine == "marker" or (engine == "auto" and deep):
        return convert_marker(pdf, img_dir), "marker"
    md, scanned = convert_pymupdf(pdf, img_dir)
    if scanned:
        if engine == "auto":
            log.warning("%s looks scanned (no text layer); switching to marker", pdf.name)
            shutil.rmtree(img_dir, ignore_errors=True)
            return convert_marker(pdf, img_dir), "marker"
        log.warning(
            "%s looks scanned (almost no text layer); pymupdf output will be mostly "
            "empty. Re-run with -e marker or -e auto for OCR.", pdf.name)
    return md, "pymupdf"


# --------------------------------------------------------------------------- #
# Driver
# --------------------------------------------------------------------------- #
def _discard(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
    else:
        path.unlink(missing_ok=True)


def _commit(part_md: Path, md_path: Path, part_img: Path, img_dir: Path, old_img: Path) -> None:
    """Swap finished staging output into place; roll back to the previous output on error."""
    moved_old = swapped_new = False
    try:
        if img_dir.exists():
            img_dir.rename(old_img)
            moved_old = True
        if part_img.exists():
            part_img.rename(img_dir)
            swapped_new = True
        part_md.replace(md_path)
    except BaseException:
        if swapped_new:
            img_dir.rename(part_img)
        if moved_old:
            old_img.rename(img_dir)
        raise
    _discard(old_img)


def _release_vram() -> None:
    try:
        torch = sys.modules.get('torch')  # only loaded if marker was used
        if torch is not None and torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def process(pdf: Path, out_dir: Path, engine: str, deep: bool, overwrite: bool) -> str:
    """Return one of: 'done', 'skipped'. Raises on failure.

    All output is staged in <stem>.md.part / <stem>_images.part; the previous .md and
    image folder are only replaced once the whole conversion has succeeded."""
    md_path = out_dir / f"{pdf.stem}.md"
    img_dir = out_dir / f"{pdf.stem}_images"
    part_md = out_dir / f"{pdf.stem}.md.part"
    part_img = out_dir / f"{pdf.stem}_images.part"
    old_img = out_dir / f"{pdf.stem}_images.old"
    if md_path.exists() and not overwrite:
        return "skipped"

    for stale in (part_md, part_img, old_img):  # leftovers from an interrupted run
        _discard(stale)
    try:
        md, used = convert_one(pdf, part_img, engine, deep)
        md = link_images(md, img_dir.name, strip_prefix=f"{pdf.name}-")
        remove_if_empty(part_img)
        part_md.write_text(md, encoding="utf-8")
        _commit(part_md, md_path, part_img, img_dir, old_img)
    except BaseException:
        _discard(part_md)
        _discard(part_img)
        raise
    finally:
        _release_vram()
    n_img = len(list(img_dir.iterdir())) if img_dir.exists() else 0
    log.info("OK  %s [%s] -> %s (%d chars, %d images)", pdf.name, used, md_path.name, len(md), n_img)
    return "done"


def parse_args(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Convert scientific PDFs to Markdown with extracted figures.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("-i", "--input", required=True, help="PDF file or directory of PDFs")
    ap.add_argument("-o", "--output", default="./markdown_papers", help="output directory")
    ap.add_argument("-e", "--engine", choices=["auto", "pymupdf", "marker"], default="pymupdf")
    ap.add_argument("--deep", action="store_true",
                    help="with --engine auto: force marker (deep-learning) parsing")
    ap.add_argument("--overwrite", action="store_true",
                    help="re-convert files whose .md already exists (default: skip)")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    try:
        pdfs = collect_pdfs(Path(args.input).expanduser())
    except (FileNotFoundError, ValueError) as e:
        log.error("%s", e)
        return 2
    if not pdfs:
        log.error("No PDF files found in %s", args.input)
        return 2

    out_dir = Path(args.output).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    counts = {"done": 0, "skipped": 0, "failed": 0}
    t0 = time.time()
    for n, pdf in enumerate(pdfs, 1):
        log.info("[%d/%d] %s", n, len(pdfs), pdf.name)
        try:
            counts[process(pdf, out_dir, args.engine, args.deep, args.overwrite)] += 1
        except KeyboardInterrupt:
            log.error("Interrupted; re-run to resume (finished files are skipped).")
            return 130
        except Exception as e:  # keep batch going; report at the end
            counts["failed"] += 1
            log.error("FAIL %s: %s: %s", pdf.name, type(e).__name__, e)
            log.debug("traceback", exc_info=True)

    log.info("Finished in %.1fs: %d converted, %d skipped, %d failed",
             time.time() - t0, counts["done"], counts["skipped"], counts["failed"])
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
