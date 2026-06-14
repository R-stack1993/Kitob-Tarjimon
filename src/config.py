"""
Markaziy konfiguratsiya.

Bu yerda tillar, OCR va tarjima sozlamalari saqlanadi.
Yangi til qo'shish uchun faqat shu fayldagi `SOURCE_LANGUAGES` lug'atiga
yangi yozuv qo'shish kifoya — qolgan kod o'zgarmaydi.
"""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Language:
    """Bitta til haqidagi ma'lumot.

    Attributes:
        name: Foydalanuvchiga ko'rinadigan nom (masalan, "Turkcha").
        tesseract_code: Tesseract OCR uchun til kodi (masalan, "tur").
        translator_code: Tarjima xizmati uchun til kodi (masalan, "tr").
    """

    name: str
    tesseract_code: str
    translator_code: str


# --- Maqsad til (hozircha faqat o'zbekcha) ---
TARGET_LANGUAGE = Language(
    name="O'zbekcha",
    tesseract_code="uzb",
    translator_code="uz",
)


# --- Manba tillar ---
# Hozircha turkcha. Keyinchalik shu lug'atga yangi til qo'shish kifoya.
# Masalan: "Inglizcha": Language("Inglizcha", "eng", "en")
SOURCE_LANGUAGES: dict[str, Language] = {
    "Turkcha": Language(name="Turkcha", tesseract_code="tur", translator_code="tr"),
}

# Standart (default) manba til
DEFAULT_SOURCE_LANGUAGE = "Turkcha"


@dataclass(frozen=True)
class OCRSettings:
    """Tesseract OCR sozlamalari."""

    # Page Segmentation Mode: 3 = to'liq avtomatik sahifa segmentatsiyasi
    psm: int = 3
    # OCR Engine Mode: 3 = standart (LSTM)
    oem: int = 3
    # Aniqlangan matnning minimal ishonch darajasi (0-100). Bundan past bo'lsa tashlab yuboriladi.
    min_confidence: float = 40.0


@dataclass(frozen=True)
class RenderSettings:
    """Tarjima qilingan matnni rasmga chizish sozlamalari."""

    # Unicode shrift yo'li (o'zbek lotin va kirill harflarini qo'llaydi).
    # Linux/Streamlit Cloud'da DejaVuSans yoki Noto Sans odatda mavjud bo'ladi.
    font_candidates: tuple[str, ...] = field(
        default_factory=lambda: (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
            "/Library/Fonts/Arial Unicode.ttf",
            "C:/Windows/Fonts/arial.ttf",
        )
    )
    # Matn rangi (RGB). None bo'lsa — asl rasmdan avtomatik aniqlanadi.
    text_color: tuple[int, int, int] | None = None
    # Minimal va maksimal shrift o'lchami (piksel).
    min_font_size: int = 10
    max_font_size: int = 64
    # Eski matnni o'chirishda bbox atrofiga qo'shiladigan "padding" (piksel).
    bbox_padding: int = 2


# Global yagona nusxalar (singleton)
OCR_SETTINGS = OCRSettings()
RENDER_SETTINGS = RenderSettings()


# Windows'da Tesseract odatda PATH'ga qo'shilmaydi. Quyidagi standart
# joylarni avtomatik tekshiramiz, shunda foydalanuvchi qo'lda sozlamasa ham bo'ladi.
TESSERACT_CMD_CANDIDATES: tuple[str, ...] = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    os.path.expanduser(r"~\AppData\Local\Tesseract-OCR\tesseract.exe"),
    os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
    "/opt/homebrew/bin/tesseract",
    "/usr/local/bin/tesseract",
    "/usr/bin/tesseract",
)


def resolve_tesseract_cmd() -> str | None:
    """Tesseract dasturining bajariladigan faylini topadi.

    Tartib:
        1. `TESSERACT_CMD` muhit o'zgaruvchisi (agar belgilangan bo'lsa).
        2. Tizim PATH'idan (`shutil.which`).
        3. Keng tarqalgan o'rnatish joylari (ayniqsa Windows uchun).

    Returns:
        Tesseract bajariladigan fayl yo'li yoki topilmasa None.
        PATH'da topilsa ham yo'lni qaytaradi (None faqat hech narsa topilmaganda).
    """
    # 1) Muhit o'zgaruvchisi
    env_cmd = os.environ.get("TESSERACT_CMD")
    if env_cmd and os.path.isfile(env_cmd):
        return env_cmd

    # 2) PATH'da bormi?
    in_path = shutil.which("tesseract")
    if in_path:
        return in_path

    # 3) Standart joylar
    for candidate in TESSERACT_CMD_CANDIDATES:
        if os.path.isfile(candidate):
            return candidate

    return None


def resolve_font_path() -> str | None:
    """Tizimda mavjud birinchi mos shriftni topadi.

    Tartib:
        1. Konfiguratsiyadagi ma'lum yo'llar.
        2. `fc-match` (fontconfig) yordamida tizim standart shriftini topish.
        3. Keng tarqalgan shrift papkalaridan istalgan .ttf/.otf faylni izlash.

    Returns:
        Topilgan shrift yo'li yoki hech biri topilmasa None.
    """
    # 1) Ma'lum yo'llar
    for path in RENDER_SETTINGS.font_candidates:
        if os.path.isfile(path):
            return path

    # 2) fontconfig orqali (Linux/macOS)
    fc_match = shutil.which("fc-match")
    if fc_match:
        try:
            output = subprocess.run(
                [fc_match, "-f", "%{file}", "sans-serif"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            ).stdout.strip()
            if output and os.path.isfile(output):
                return output
        except (OSError, subprocess.SubprocessError):
            pass

    # 3) Keng tarqalgan papkalardan izlash
    search_dirs = (
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        os.path.expanduser("~/.fonts"),
        "/Library/Fonts",
        "C:/Windows/Fonts",
    )
    for directory in search_dirs:
        if not os.path.isdir(directory):
            continue
        for ext in ("ttf", "otf"):
            matches = glob.glob(
                os.path.join(directory, "**", f"*.{ext}"), recursive=True
            )
            if matches:
                return sorted(matches)[0]

    return None
