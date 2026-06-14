"""
OCR moduli — Tesseract yordamida rasmdan matnni o'qiydi.

Matnni qatorlar (line) bo'yicha guruhlab, har bir qatorning matni va
koordinatasini (bounding box) qaytaradi. Bu koordinatalar keyinchalik
tarjima qilingan matnni aynan o'sha joyga chizish uchun ishlatiladi.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytesseract
from PIL import Image

from .config import OCR_SETTINGS, Language, resolve_tesseract_cmd

# Import paytida Tesseract bajariladigan faylini avtomatik aniqlaymiz.
# Bu, ayniqsa, Windows'da PATH sozlanmagan bo'lsa ham ilovani ishlatadi.
_TESSERACT_CMD = resolve_tesseract_cmd()
if _TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = _TESSERACT_CMD


@dataclass
class TextLine:
    """Rasmdagi bitta matn qatori.

    Attributes:
        text: Qatordagi matn.
        left, top, width, height: Qatorning bounding box koordinatalari (piksel).
        confidence: OCR ishonch darajasi (0-100), qator bo'yicha o'rtacha.
    """

    text: str
    left: int
    top: int
    width: int
    height: int
    confidence: float

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height

    @property
    def box(self) -> tuple[int, int, int, int]:
        """(left, top, right, bottom) ko'rinishida qaytaradi."""
        return (self.left, self.top, self.right, self.bottom)


def _line_key(data: dict, index: int) -> tuple[int, int, int]:
    """Tesseract natijasidagi so'zni qaysi qatorga tegishli ekanini aniqlaydi.

    block_num + par_num + line_num birgalikda yagona qatorni belgilaydi.
    """
    return (
        data["block_num"][index],
        data["par_num"][index],
        data["line_num"][index],
    )


def extract_text_lines(
    image: Image.Image,
    language: Language,
    min_confidence: float | None = None,
) -> list[TextLine]:
    """Rasmdan matn qatorlarini koordinatalari bilan ajratib oladi.

    Args:
        image: PIL Image (RGB).
        language: Manba til (config.Language).
        min_confidence: Minimal ishonch darajasi. None bo'lsa, config'dan olinadi.

    Returns:
        TextLine ob'ektlari ro'yxati.
    """
    if min_confidence is None:
        min_confidence = OCR_SETTINGS.min_confidence

    config = f"--oem {OCR_SETTINGS.oem} --psm {OCR_SETTINGS.psm}"

    data = pytesseract.image_to_data(
        image,
        lang=language.tesseract_code,
        config=config,
        output_type=pytesseract.Output.DICT,
    )

    # So'zlarni qatorlar bo'yicha guruhlaymiz
    lines: dict[tuple[int, int, int], dict] = {}
    n_boxes = len(data["text"])

    for i in range(n_boxes):
        word = data["text"][i].strip()
        if not word:
            continue

        try:
            conf = float(data["conf"][i])
        except (ValueError, TypeError):
            conf = -1.0

        if conf < min_confidence:
            continue

        key = _line_key(data, i)
        left, top = data["left"][i], data["top"][i]
        width, height = data["width"][i], data["height"][i]

        if key not in lines:
            lines[key] = {
                "words": [],
                "left": left,
                "top": top,
                "right": left + width,
                "bottom": top + height,
                "conf_sum": 0.0,
                "count": 0,
            }

        entry = lines[key]
        entry["words"].append(word)
        entry["left"] = min(entry["left"], left)
        entry["top"] = min(entry["top"], top)
        entry["right"] = max(entry["right"], left + width)
        entry["bottom"] = max(entry["bottom"], top + height)
        entry["conf_sum"] += conf
        entry["count"] += 1

    result: list[TextLine] = []
    for entry in lines.values():
        if entry["count"] == 0:
            continue
        text = " ".join(entry["words"])
        result.append(
            TextLine(
                text=text,
                left=entry["left"],
                top=entry["top"],
                width=entry["right"] - entry["left"],
                height=entry["bottom"] - entry["top"],
                confidence=entry["conf_sum"] / entry["count"],
            )
        )

    # O'qish tartibida (yuqoridan pastga, chapdan o'ngga) saralaymiz
    result.sort(key=lambda ln: (ln.top, ln.left))
    return result


def get_available_languages() -> list[str]:
    """Tesseract'da o'rnatilgan til kodlari ro'yxatini qaytaradi.

    Returns:
        Mavjud til kodlari (masalan, ["eng", "tur", "uzb"]). Xatolik bo'lsa
        bo'sh ro'yxat.
    """
    try:
        return list(pytesseract.get_languages(config=""))
    except Exception:
        return []
