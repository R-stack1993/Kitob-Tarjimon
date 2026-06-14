# 📚 Kitob-Tarjimon

Rasmli kitob sahifalarini **o'z dizaynini saqlagan holda** tarjima qiluvchi veb-ilova.
Dastur rasmdagi matnni o'qiydi (OCR), tarjima qiladi va tarjimani matnning
**aynan o'z o'rniga** joylashtiradi.

> Hozircha: **Turkcha → O'zbekcha**. Loyiha modulli tuzilgani uchun keyinchalik
> boshqa tillarni qo'shish oson.

---

## ✨ Imkoniyatlar

- 🔤 **OCR** — Tesseract orqali rasmdan matnni qatorma-qator o'qish
- 🌐 **Tarjima** — bepul Google Translate (`deep-translator`) orqali
- 🖼️ **O'z o'rnida almashtirish** — eski matn o'chiriladi, tarjima o'sha joyga chiziladi
- 🎈 **Oson veb-interfeys** — Streamlit, brauzerda ishlaydi
- 🧩 **Modulli dizayn** — yangi til yoki tarjima motorini qo'shish oson

---

## 🛠️ Texnologiyalar

| Qatlam | Texnologiya |
|--------|-------------|
| Til | Python 3.10+ |
| Veb UI | Streamlit |
| OCR | Tesseract (`pytesseract`) |
| Tarjima | `deep-translator` (Google) |
| Rasm | Pillow, OpenCV, NumPy |

---

## 🚀 Lokal ishga tushirish

### 1. Tesseract OCR'ni o'rnating (tizim darajasida)

**Ubuntu / Debian:**
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-tur tesseract-ocr-uzb
```

**macOS (Homebrew):**
```bash
brew install tesseract tesseract-lang
```

**Windows:**
[Tesseract o'rnatuvchisini](https://github.com/UB-Mannheim/tesseract/wiki) yuklab oling
va o'rnatish vaqtida turkcha (`tur`) va o'zbekcha (`uzb`) til paketlarini tanlang.

### 2. Python paketlarini o'rnating

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Ilovani ishga tushiring

```bash
streamlit run app.py
```

Brauzerda `http://localhost:8501` ochiladi.

---

## ☁️ Streamlit Cloud'da bepul joylashtirish

1. Loyihani GitHub'ga yuklang.
2. [share.streamlit.io](https://share.streamlit.io) saytiga kiring.
3. Repozitoriyani tanlab, asosiy fayl sifatida `app.py` ni ko'rsating.

> `packages.txt` fayli Tesseract va til paketlarini avtomatik o'rnatadi —
> qo'shimcha sozlash shart emas.

---

## 🧩 Yangi til qo'shish

Faqat `src/config.py` faylidagi `SOURCE_LANGUAGES` lug'atiga yangi yozuv qo'shing:

```python
SOURCE_LANGUAGES = {
    "Turkcha": Language(name="Turkcha", tesseract_code="tur", translator_code="tr"),
    "Inglizcha": Language(name="Inglizcha", tesseract_code="eng", translator_code="en"),
}
```

Va `packages.txt` ga tegishli Tesseract til paketini qo'shing (masalan, `tesseract-ocr-eng`).
Qolgan kod o'zgarmaydi.

---

## 📁 Loyiha tuzilmasi

```
Kitob-Tarjimon/
├── app.py                  # Streamlit veb-interfeys
├── requirements.txt        # Python paketlari
├── packages.txt            # Tizim paketlari (Streamlit Cloud uchun)
├── README.md
└── src/
    ├── __init__.py
    ├── config.py           # Tillar va sozlamalar (markaziy)
    ├── ocr.py              # Tesseract OCR — matn + koordinatalar
    ├── translator.py       # Modulli tarjima motori
    ├── image_processor.py  # Eski matnni o'chirib, tarjimani chizish
    └── pipeline.py         # OCR -> Tarjima -> Rasm (birlashtiruvchi)
```

---

## ⚠️ Eslatmalar va cheklovlar

- **Internet kerak:** Google Translate onlayn ishlaydi.
- **Shrift sifati:** Murakkab dizaynli sahifalarda asl shrift 100% saqlanmasligi mumkin.
- **OCR sifati:** Yuqori aniqlik uchun sifatli (tiniq, to'g'ri yo'naltirilgan) rasm yuklang.
- Bepul Google Translate'ning so'rovlar soniga cheklovi bo'lishi mumkin.
