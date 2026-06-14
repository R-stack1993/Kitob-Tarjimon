"""
Rasm ishlash moduli.

Vazifasi: aniqlangan matn qatorlarining o'rnini fon rangiga bo'yab (eski
matnni "o'chirib"), o'sha joyga tarjima qilingan matnni mos o'lchamda chizish.
Natijada — rasm dizayni saqlangan holda, faqat matn tarjima qilingan bo'ladi.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .config import RENDER_SETTINGS, resolve_font_path
from .ocr import TextLine


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Berilgan o'lchamda Unicode shriftni yuklaydi.

    Shrift topilmasa, Pillow'ning standart shriftiga qaytadi (bu holda
    o'lcham aniq bo'lmaydi, lekin dastur ishlashda davom etadi).
    """
    font_path = resolve_font_path()
    if font_path:
        try:
            return ImageFont.truetype(font_path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _sample_background_color(
    image_array: np.ndarray, line: TextLine
) -> tuple[int, int, int]:
    """Matn qatori atrofidan fon rangini namuna sifatida oladi.

    Qator chegarasidan biroz tashqaridagi piksellarning median rangini
    qaytaradi — bu odatda fon rangi bo'ladi.
    """
    h, w = image_array.shape[:2]
    pad = max(3, line.height // 3)

    # Qator atrofidagi "halqa" (ramka) hududidan piksel yig'amiz
    top = max(0, line.top - pad)
    bottom = min(h, line.bottom + pad)
    left = max(0, line.left - pad)
    right = min(w, line.right + pad)

    region = image_array[top:bottom, left:right]
    if region.size == 0:
        return (255, 255, 255)

    # Ichki (matn) hududni chetlab, faqat chekka piksellardan namuna olamiz
    samples = []
    inner_top = line.top - top
    inner_bottom = line.bottom - top
    inner_left = line.left - left
    inner_right = line.right - left

    # Yuqori va pastki chiziqlar
    if inner_top > 0:
        samples.append(region[:inner_top, :].reshape(-1, region.shape[2]))
    if inner_bottom < region.shape[0]:
        samples.append(region[inner_bottom:, :].reshape(-1, region.shape[2]))
    # Chap va o'ng chiziqlar
    if inner_left > 0:
        samples.append(region[:, :inner_left].reshape(-1, region.shape[2]))
    if inner_right < region.shape[1]:
        samples.append(region[:, inner_right:].reshape(-1, region.shape[2]))

    if not samples:
        pixels = region.reshape(-1, region.shape[2])
    else:
        pixels = np.concatenate(samples, axis=0)

    median = np.median(pixels[:, :3], axis=0)
    return tuple(int(c) for c in median)


def _is_dark(color: tuple[int, int, int]) -> bool:
    """Rang to'qmi (qorami) — matn rangini tanlash uchun ishlatiladi."""
    # Yorqinlikni (luminance) hisoblaymiz
    r, g, b = color
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return luminance < 128


def _fit_font_size(
    text: str, max_width: int, max_height: int
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Matn berilgan kenglik va balandlikka sig'adigan eng katta shriftni topadi."""
    lo = RENDER_SETTINGS.min_font_size
    hi = min(RENDER_SETTINGS.max_font_size, max(max_height, RENDER_SETTINGS.min_font_size))
    best_font = _load_font(lo)

    # Balandlikni asos qilib, kenglikni tekshirib eng mos o'lchamni binary search bilan topamiz
    while lo <= hi:
        mid = (lo + hi) // 2
        font = _load_font(mid)
        bbox = font.getbbox(text)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        if text_w <= max_width and text_h <= max_height:
            best_font = font
            lo = mid + 1
        else:
            hi = mid - 1

    return best_font


def render_translation(
    image: Image.Image,
    lines: list[TextLine],
    translations: list[str],
) -> Image.Image:
    """Tarjima qilingan matnni rasmga o'z o'rnida chizadi.

    Args:
        image: Asl rasm (PIL Image).
        lines: OCR aniqlagan matn qatorlari.
        translations: Har bir qatorga mos tarjima (lines bilan bir tartibda).

    Returns:
        Tarjima qilingan yangi rasm (asl rasm o'zgartirilmaydi).
    """
    if len(lines) != len(translations):
        raise ValueError("lines va translations uzunligi bir xil bo'lishi kerak.")

    result = image.convert("RGB").copy()
    image_array = np.array(result)
    draw = ImageDraw.Draw(result)
    pad = RENDER_SETTINGS.bbox_padding

    for line, translated in zip(lines, translations):
        translated = (translated or "").strip()
        if not translated:
            continue

        # 1) Fon rangini aniqlaymiz
        bg_color = _sample_background_color(image_array, line)

        # 2) Eski matnni fon rangiga bo'yaymiz
        erase_box = (
            max(0, line.left - pad),
            max(0, line.top - pad),
            line.right + pad,
            line.bottom + pad,
        )
        draw.rectangle(erase_box, fill=bg_color)

        # 3) Matn rangini tanlaymiz (konfiguratsiyada belgilanmagan bo'lsa, fonga qarab)
        if RENDER_SETTINGS.text_color is not None:
            text_color = RENDER_SETTINGS.text_color
        else:
            text_color = (0, 0, 0) if not _is_dark(bg_color) else (255, 255, 255)

        # 4) Tarjimani qatorga sig'adigan o'lchamda chizamiz
        box_width = max(1, line.width)
        box_height = max(1, line.height)
        font = _fit_font_size(translated, box_width, box_height)

        # Matnni qator markaziga vertikal joylashtiramiz
        bbox = font.getbbox(translated)
        text_h = bbox[3] - bbox[1]
        text_y = line.top + (box_height - text_h) // 2 - bbox[1]
        draw.text((line.left, text_y), translated, fill=text_color, font=font)

    return result


def draw_detection_boxes(
    image: Image.Image, lines: list[TextLine]
) -> Image.Image:
    """Aniqlangan matn qatorlarini ramka bilan ko'rsatadi (debug / oldindan ko'rish)."""
    result = image.convert("RGB").copy()
    draw = ImageDraw.Draw(result)
    for line in lines:
        draw.rectangle(line.box, outline=(255, 0, 0), width=2)
    return result
