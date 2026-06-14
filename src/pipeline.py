"""
Pipeline — barcha bosqichlarni birlashtiruvchi modul.

OCR -> Tarjima -> Rasmga chizish ketma-ketligini bitta funksiyada birlashtiradi.
Streamlit UI ham, kelajakdagi CLI yoki boshqa interfeys ham shu moduldan
foydalanishi mumkin.
"""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image

from .config import Language, TARGET_LANGUAGE
from .image_processor import render_translation
from .ocr import TextLine, extract_text_lines
from .translator import TranslationEngine, get_default_engine


@dataclass
class TranslationResult:
    """Tarjima jarayonining yakuniy natijasi.

    Attributes:
        translated_image: Tarjima qilingan rasm.
        lines: Aniqlangan matn qatorlari.
        translations: Har bir qatorga mos tarjima.
    """

    translated_image: Image.Image
    lines: list[TextLine]
    translations: list[str]

    @property
    def line_count(self) -> int:
        return len(self.lines)


def translate_image(
    image: Image.Image,
    source_language: Language,
    target_language: Language = TARGET_LANGUAGE,
    engine: TranslationEngine | None = None,
    min_confidence: float | None = None,
) -> TranslationResult:
    """Rasmni to'liq tarjima qiladi: OCR -> tarjima -> rasmga chizish.

    Args:
        image: Kirish rasmi (PIL Image).
        source_language: Manba til.
        target_language: Maqsad til (standart: o'zbekcha).
        engine: Tarjima motori. None bo'lsa, standart motor ishlatiladi.
        min_confidence: OCR minimal ishonch darajasi.

    Returns:
        TranslationResult.
    """
    if engine is None:
        engine = get_default_engine()

    rgb_image = image.convert("RGB")

    # 1) OCR — matn qatorlarini ajratamiz
    lines = extract_text_lines(rgb_image, source_language, min_confidence)

    if not lines:
        return TranslationResult(
            translated_image=rgb_image.copy(),
            lines=[],
            translations=[],
        )

    # 2) Tarjima
    texts = [line.text for line in lines]
    translations = engine.translate_batch(texts, source_language, target_language)

    # 3) Rasmga chizish
    translated_image = render_translation(rgb_image, lines, translations)

    return TranslationResult(
        translated_image=translated_image,
        lines=lines,
        translations=translations,
    )
