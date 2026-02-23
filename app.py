import io
import re
import sys
import tempfile
from pathlib import Path

from docx import Document
from flask import Flask, render_template, request, send_file
from PIL import Image
import pypdfium2 as pdfium
import pytesseract

app = Flask(__name__)

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp"}
ALLOWED_PAGE_ZONES = {"bottom", "top", "left", "right"}


def image_sort_key(filename: str) -> tuple[int, list[int], str]:
    clean_name = Path(filename).name
    numbers = [int(value) for value in re.findall(r"\d+", clean_name)]
    if numbers:
        return (0, numbers, clean_name.lower())
    return (1, [], clean_name.lower())


def extract_page_zone(image: Image.Image, page_zone: str) -> Image.Image:
    width, height = image.size

    if page_zone == "top":
        top_bottom = int(height * 0.18)
        return image.crop((0, 0, width, top_bottom))
    if page_zone == "left":
        left_right = int(width * 0.22)
        return image.crop((0, 0, left_right, height))
    if page_zone == "right":
        left_start = int(width * 0.78)
        return image.crop((left_start, 0, width, height))

    footer_top = int(height * 0.82)
    return image.crop((0, footer_top, width, height))


def detect_footer_page_number(image_bytes: bytes, lang: str, page_zone: str) -> int | None:
    with Image.open(io.BytesIO(image_bytes)) as img:
        rgb_image = img.convert("RGB")
        footer_crop = extract_page_zone(rgb_image, page_zone=page_zone)

    footer_text = pytesseract.image_to_string(
        footer_crop,
        lang=lang,
        config="--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789",
    )

    numbers = re.findall(r"\d+", footer_text)
    if not numbers:
        return None
    return int(numbers[-1])


def ocr_image_bytes(image_bytes: bytes, lang: str, psm: int) -> str:
    config = f"--oem 3 --psm {psm}"
    with Image.open(io.BytesIO(image_bytes)) as img:
        rgb_image = img.convert("RGB")
        return pytesseract.image_to_string(rgb_image, lang=lang, config=config)


def ocr_pdf_bytes(pdf_bytes: bytes, lang: str, psm: int, dpi: int) -> str:
    config = f"--oem 3 --psm {psm}"
    pages_text: list[str] = []

    with tempfile.NamedTemporaryFile(suffix=".pdf") as temp_pdf:
        temp_pdf.write(pdf_bytes)
        temp_pdf.flush()
        pdf = pdfium.PdfDocument(temp_pdf.name)

        for index in range(len(pdf)):
            page = pdf[index]
            bitmap = page.render(scale=dpi / 72)
            pil_image = bitmap.to_pil().convert("RGB")
            text = pytesseract.image_to_string(pil_image, lang=lang, config=config)
            pages_text.append(f"\n===== Page {index + 1} =====\n{text.strip()}\n")

    return "\n".join(pages_text).strip() + "\n"


def build_docx_bytes(text: str) -> io.BytesIO:
    document = Document()
    for paragraph_text in text.split("\n\n"):
        clean_text = paragraph_text.strip()
        if clean_text:
            document.add_paragraph(clean_text)

    output_stream = io.BytesIO()
    document.save(output_stream)
    output_stream.seek(0)
    return output_stream


def check_tesseract_available() -> str | None:
    try:
        _ = pytesseract.get_tesseract_version()
        return None
    except Exception:
        return (
            "Tesseract OCR introuvable. Installez-le puis relancez. "
            "Ubuntu: sudo apt update && sudo apt install -y tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng"
        )


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html", error=None)

    error = check_tesseract_available()
    if error:
        return render_template("index.html", error=error), 500

    lang = request.form.get("lang", "fra+eng").strip() or "fra+eng"
    psm = int(request.form.get("psm", "3"))
    dpi = int(request.form.get("dpi", "300"))
    output_format = request.form.get("output_format", "txt").lower()
    page_zone = request.form.get("page_zone", "bottom").lower()
    if page_zone not in ALLOWED_PAGE_ZONES:
        page_zone = "bottom"

    pdf_file = request.files.get("pdf_file")
    image_file = request.files.get("image_file")
    folder_images = request.files.getlist("folder_images")
    folder_images = [file for file in folder_images if file and file.filename]

    try:
        if pdf_file and pdf_file.filename:
            text = ocr_pdf_bytes(pdf_file.read(), lang=lang, psm=psm, dpi=dpi)
        elif folder_images:
            supported_images = []
            for file in folder_images:
                suffix = Path(file.filename).suffix.lower()
                if suffix in ALLOWED_IMAGE_EXTENSIONS:
                    supported_images.append(file)

            if not supported_images:
                return render_template(
                    "index.html",
                    error="Aucune image valide trouvée dans le dossier.",
                ), 400

            prepared_images = []
            for file in supported_images:
                image_bytes = file.read()
                page_number = detect_footer_page_number(image_bytes, lang=lang, page_zone=page_zone)
                prepared_images.append(
                    {
                        "filename": file.filename,
                        "bytes": image_bytes,
                        "page_number": page_number,
                    }
                )

            ordered_images = sorted(
                prepared_images,
                key=lambda item: (
                    0 if item["page_number"] is not None else 1,
                    item["page_number"] if item["page_number"] is not None else 10**9,
                    image_sort_key(item["filename"]),
                ),
            )

            chunks: list[str] = []
            for idx, item in enumerate(ordered_images, start=1):
                extracted_text = ocr_image_bytes(item["bytes"], lang=lang, psm=psm).strip()
                footer_number = item["page_number"]
                if footer_number is not None:
                    header = f"===== Page {footer_number}: {Path(item['filename']).name} ====="
                else:
                    header = f"===== Image {idx}: {Path(item['filename']).name} ====="
                chunks.append(f"\n{header}\n{extracted_text}\n")
            text = "\n".join(chunks).strip() + "\n"
        elif image_file and image_file.filename:
            suffix = Path(image_file.filename).suffix.lower()
            if suffix not in ALLOWED_IMAGE_EXTENSIONS:
                return render_template("index.html", error="Format image non supporté."), 400
            text = ocr_image_bytes(image_file.read(), lang=lang, psm=psm)
        else:
            return render_template(
                "index.html",
                error="Ajoutez soit un PDF, soit une image, soit un dossier d'images.",
            ), 400
    except Exception as exc:
        return render_template("index.html", error=f"Erreur OCR: {exc}"), 500

    if output_format == "docx":
        docx_stream = build_docx_bytes(text)
        return send_file(
            docx_stream,
            as_attachment=True,
            download_name="ocr_result.docx",
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    text_stream = io.BytesIO(text.encode("utf-8"))
    return send_file(
        text_stream,
        as_attachment=True,
        download_name="ocr_result.txt",
        mimetype="text/plain; charset=utf-8",
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5059, debug=True)
