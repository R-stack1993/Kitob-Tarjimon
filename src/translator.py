"""
Tarjima moduli — modulli (almashtiriladigan) dizayn.

`TranslationEngine` — abstrakt interfeys. Hozir uning yagona amalga oshirilishi
`GoogleTranslationEngine` (bepul, `deep-translator` orqali). Kelajakda boshqa
motor (masalan, offline yoki boshqa API) qo'shish uchun shu interfeysni
amalga oshirish kifoya.

Batch (ko'p qatorli) tarjima va kesh (cache) qo'llab-quvvatlanadi.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .config import Language


class TranslationError(Exception):
    """Tarjima jarayonidagi xatoliklar uchun."""


class TranslationEngine(ABC):
    """Tarjima motori uchun abstrakt interfeys.

    Yangi motor qo'shish uchun shu klassdan meros olib, `translate` va
    `translate_batch` metodlarini amalga oshiring.
    """

    @abstractmethod
    def translate(self, text: str, source: Language, target: Language) -> str:
        """Bitta matnni tarjima qiladi."""

    @abstractmethod
    def translate_batch(
        self, texts: list[str], source: Language, target: Language
    ) -> list[str]:
        """Bir nechta matnni tarjima qiladi (tartibi saqlanadi)."""


class GoogleTranslationEngine(TranslationEngine):
    """Google Translate (bepul) asosidagi tarjima motori.

    `deep-translator` kutubxonasidan foydalanadi. Internet talab qiladi.
    Tarjimalar keshga olinadi, shuning uchun bir xil matn qayta tarjima
    qilinmaydi.
    """

    def __init__(self) -> None:
        self._cache: dict[tuple[str, str, str], str] = {}

    def _get_translator(self, source: Language, target: Language):
        # Import shu yerda — kutubxona o'rnatilmagan bo'lsa ham modul yuklanaveradi.
        try:
            from deep_translator import GoogleTranslator
        except ImportError as exc:  # pragma: no cover
            raise TranslationError(
                "deep-translator o'rnatilmagan. `pip install deep-translator` ni bajaring."
            ) from exc

        return GoogleTranslator(
            source=source.translator_code,
            target=target.translator_code,
        )

    def translate(self, text: str, source: Language, target: Language) -> str:
        text = text.strip()
        if not text:
            return ""

        cache_key = (source.translator_code, target.translator_code, text)
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            translator = self._get_translator(source, target)
            result = translator.translate(text) or ""
        except Exception as exc:
            raise TranslationError(f"Tarjima xatosi: {exc}") from exc

        self._cache[cache_key] = result
        return result

    def translate_batch(
        self, texts: list[str], source: Language, target: Language
    ) -> list[str]:
        if not texts:
            return []

        # Keshda yo'q matnlarni aniqlaymiz
        to_translate: list[str] = []
        for text in texts:
            stripped = text.strip()
            cache_key = (source.translator_code, target.translator_code, stripped)
            if stripped and cache_key not in self._cache:
                to_translate.append(stripped)

        # Yangi matnlarni tarjima qilamiz (takrorlanmaydigan)
        unique = list(dict.fromkeys(to_translate))
        if unique:
            try:
                translator = self._get_translator(source, target)
                translated = translator.translate_batch(unique)
            except Exception as exc:
                raise TranslationError(f"Batch tarjima xatosi: {exc}") from exc

            for original, result in zip(unique, translated):
                cache_key = (
                    source.translator_code,
                    target.translator_code,
                    original,
                )
                self._cache[cache_key] = result or ""

        # Natijani asl tartibda yig'amiz
        output: list[str] = []
        for text in texts:
            stripped = text.strip()
            if not stripped:
                output.append("")
                continue
            cache_key = (source.translator_code, target.translator_code, stripped)
            output.append(self._cache.get(cache_key, ""))
        return output


def get_default_engine() -> TranslationEngine:
    """Standart tarjima motorini qaytaradi.

    Kelajakda bu yerda konfiguratsiyaga qarab boshqa motor tanlanishi mumkin.
    """
    return GoogleTranslationEngine()
