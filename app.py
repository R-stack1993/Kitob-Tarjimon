"""
Kitob-Tarjimon — Streamlit veb-ilova.

Rasmli kitob sahifasini yuklang, dastur undagi matnni o'qib, o'zbekchaga
tarjima qiladi va tarjimani rasmning o'z o'rniga joylashtirib qaytaradi.

Ishga tushirish:
    streamlit run app.py
"""

from __future__ import annotations

import io

import streamlit as st
from PIL import Image

from src.config import (
    DEFAULT_SOURCE_LANGUAGE,
    OCR_SETTINGS,
    SOURCE_LANGUAGES,
    TARGET_LANGUAGE,
)
from src.image_processor import draw_detection_boxes
from src.ocr import get_available_languages
from src.pipeline import translate_image
from src.translator import TranslationError, get_default_engine

st.set_page_config(
    page_title="Kitob-Tarjimon",
    page_icon="📚",
    layout="wide",
)


def _image_to_png_bytes(image: Image.Image) -> bytes:
    """PIL rasmni yuklab olish uchun PNG baytlariga aylantiradi."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def main() -> None:
    st.title("📚 Kitob-Tarjimon")
    st.caption(
        "Rasmli kitob matnlarini o'z o'rnida tarjima qiluvchi dastur "
        f"(hozircha → {TARGET_LANGUAGE.name})."
    )

    # --- Yon panel: sozlamalar ---
    with st.sidebar:
        st.header("⚙️ Sozlamalar")

        source_name = st.selectbox(
            "Manba til",
            options=list(SOURCE_LANGUAGES.keys()),
            index=list(SOURCE_LANGUAGES.keys()).index(DEFAULT_SOURCE_LANGUAGE),
        )
        source_language = SOURCE_LANGUAGES[source_name]

        st.text_input("Maqsad til", value=TARGET_LANGUAGE.name, disabled=True)

        min_confidence = st.slider(
            "OCR ishonch darajasi (min)",
            min_value=0,
            max_value=100,
            value=int(OCR_SETTINGS.min_confidence),
            help="Yuqori qiymat — faqat aniq o'qilgan matn olinadi.",
        )

        show_boxes = st.checkbox("Aniqlangan matn ramkalarini ko'rsatish", value=False)

        st.divider()
        # Tesseract tillari o'rnatilganini tekshirish
        available = get_available_languages()
        if available:
            needed = {source_language.tesseract_code, TARGET_LANGUAGE.tesseract_code}
            missing = needed - set(available)
            if missing:
                st.warning(
                    "⚠️ Tesseract tillari yetishmayapti: "
                    + ", ".join(sorted(missing))
                    + ". `packages.txt` faylига qarang."
                )
            else:
                st.success("✅ Kerakli OCR tillari o'rnatilgan.")
        else:
            st.info("ℹ️ Tesseract holatini aniqlab bo'lmadi.")

    # --- Asosiy qism: rasm yuklash ---
    uploaded = st.file_uploader(
        "Kitob sahifasi rasmini yuklang",
        type=["png", "jpg", "jpeg", "bmp", "tiff", "webp"],
    )

    if uploaded is None:
        st.info("👆 Boshlash uchun rasm yuklang.")
        return

    image = Image.open(uploaded).convert("RGB")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Asl rasm")
        st.image(image, use_container_width=True)

    if not st.button("🔄 Tarjima qilish", type="primary"):
        return

    with st.spinner("Matn o'qilmoqda va tarjima qilinmoqda..."):
        try:
            result = translate_image(
                image,
                source_language=source_language,
                target_language=TARGET_LANGUAGE,
                engine=get_default_engine(),
                min_confidence=float(min_confidence),
            )
        except TranslationError as exc:
            st.error(f"Tarjima xatosi: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            st.error(f"Kutilmagan xatolik: {exc}")
            return

    if result.line_count == 0:
        st.warning(
            "Rasmdan matn topilmadi. Ishonch darajasini pasaytirib ko'ring "
            "yoki sifatliroq rasm yuklang."
        )
        return

    with col2:
        st.subheader("Tarjima qilingan rasm")
        st.image(result.translated_image, use_container_width=True)
        st.download_button(
            "⬇️ Yuklab olish (PNG)",
            data=_image_to_png_bytes(result.translated_image),
            file_name="tarjima.png",
            mime="image/png",
        )

    st.success(f"✅ {result.line_count} ta matn qatori tarjima qilindi.")

    if show_boxes:
        st.subheader("🔍 Aniqlangan matn ramkalari")
        st.image(
            draw_detection_boxes(image, result.lines),
            use_container_width=True,
        )

    # Matn jadvalini ko'rsatish
    with st.expander("📝 Matn (asl va tarjima)"):
        for line, translated in zip(result.lines, result.translations):
            st.markdown(f"**{source_language.name}:** {line.text}")
            st.markdown(f"**{TARGET_LANGUAGE.name}:** {translated}")
            st.divider()


if __name__ == "__main__":
    main()
