from __future__ import annotations

from io import BytesIO
from pathlib import Path

import fitz
from PIL import ImageEnhance
from PIL import ImageFilter
from PIL import ImageOps
from PIL import Image
import zxingcpp


def _append_unique_codes(target: list[str], seen: set[str], codes: list[str]) -> None:
    for code in codes:
        if code and code not in seen:
            seen.add(value := code)
            target.append(value)


def _read_unique_barcodes(image: Image.Image) -> list[str]:
    unique_codes: list[str] = []
    seen: set[str] = set()

    for barcode in zxingcpp.read_barcodes(image):
        value = barcode.text.strip()
        if value and value not in seen:
            seen.add(value)
            unique_codes.append(value)

    return unique_codes


def _binarize(image: Image.Image, threshold: int = 128) -> Image.Image:
    """Convierte a blanco/negro puro para eliminar artefactos de compresión de pantallas remotas."""
    gray = ImageOps.grayscale(image.convert("RGB"))
    return gray.point(lambda p: 255 if p > threshold else 0, "L")


def _build_image_variants(image: Image.Image) -> list[Image.Image]:
    rgb_image = image.convert("RGB")
    grayscale = ImageOps.grayscale(rgb_image)
    enhanced = ImageOps.autocontrast(grayscale)
    binary = _binarize(enhanced)
    binary_tight = _binarize(enhanced, threshold=160)
    s2 = Image.Resampling.LANCZOS

    return [
        rgb_image,
        grayscale,
        enhanced,
        binary,
        binary_tight,
        ImageEnhance.Contrast(enhanced).enhance(2.0),
        enhanced.filter(ImageFilter.SHARPEN),
        binary.resize((binary.width * 2, binary.height * 2), s2),
        binary.resize((binary.width * 3, binary.height * 3), s2),
        binary_tight.resize((binary_tight.width * 2, binary_tight.height * 2), s2),
        enhanced.resize((enhanced.width * 2, enhanced.height * 2), s2),
        enhanced.resize((enhanced.width * 3, enhanced.height * 3), s2),
    ]


def _tile_image(
    image: Image.Image,
    cols: int,
    rows: int,
    overlap: float = 0.25,
    scale: int = 1,
) -> list[Image.Image]:
    """Divide una imagen en tiles superpuestos, opcionalmente escalados."""
    w, h = image.size
    tile_w = int(w / (cols - overlap * (cols - 1)))
    tile_h = int(h / (rows - overlap * (rows - 1)))
    step_x = max(1, int(tile_w * (1 - overlap)))
    step_y = max(1, int(tile_h * (1 - overlap)))

    tiles: list[Image.Image] = []
    for row in range(rows):
        for col in range(cols):
            x0 = col * step_x
            y0 = row * step_y
            x1 = min(x0 + tile_w, w)
            y1 = min(y0 + tile_h, h)
            tile = image.crop((x0, y0, x1, y1))
            if scale > 1:
                tile = tile.resize((tile.width * scale, tile.height * scale), Image.Resampling.LANCZOS)
            tiles.append(tile)

    return tiles


def extract_barcodes_from_pdf(pdf_path: Path | str) -> list[str]:
    """Extract unique barcode values from all pages in a PDF."""
    unique_codes: list[str] = []
    seen: set[str] = set()

    with fitz.open(str(pdf_path)) as document:
        for page in document:
            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            image = Image.open(BytesIO(pixmap.tobytes("png")))
            _append_unique_codes(unique_codes, seen, _read_unique_barcodes(image))

    return unique_codes


def extract_barcodes_from_image_bytes(
    image_bytes: bytes,
    *,
    exact_length: int | None = None,
    prefer_exact_length: bool = False,
) -> list[str]:
    """Extract unique barcode values from an image represented as bytes."""
    unique_codes: list[str] = []
    seen: set[str] = set()

    image = Image.open(BytesIO(image_bytes))

    # Primera pasada: imagen completa con sus variantes
    for variant in _build_image_variants(image):
        _append_unique_codes(unique_codes, seen, _read_unique_barcodes(variant))

    # Si no encontró nada, busca en tiles superpuestos con escala creciente.
    # Cada pasada usa una grilla más fina y un factor de escala mayor
    # para cubrir casos donde el código ocupa muy pocos píxeles (zoom 100%).
    if not unique_codes:
        base = ImageOps.autocontrast(ImageOps.grayscale(image.convert("RGB")))

        # (cols, rows, scale) — de menos a más agresivo
        tile_passes = [
            (3, 2, 3),
            (4, 3, 4),
            (6, 4, 4),
            (8, 5, 5),
            (10, 6, 6),
        ]

        for cols, rows, scale in tile_passes:
            for tile in _tile_image(base, cols, rows, scale=scale):
                _append_unique_codes(unique_codes, seen, _read_unique_barcodes(tile))
            if unique_codes:
                break

    # Tercera pasada: tiles binarizados con múltiples umbrales
    # Específico para capturas de pantalla remota con artefactos de compresión
    if not unique_codes:
        gray = ImageOps.grayscale(image.convert("RGB"))
        for threshold in (100, 128, 160, 200):
            binary = gray.point(lambda p, t=threshold: 255 if p > t else 0, "L")
            for cols, rows, scale in ((4, 3, 4), (6, 4, 5), (8, 5, 6)):
                for tile in _tile_image(binary, cols, rows, scale=scale):
                    _append_unique_codes(unique_codes, seen, _read_unique_barcodes(tile))
                if unique_codes:
                    break
            if unique_codes:
                break

    if exact_length is None:
        return unique_codes

    exact_codes = [code for code in unique_codes if len(code) == exact_length]
    if exact_codes:
        return exact_codes

    if prefer_exact_length:
        return []

    return unique_codes
