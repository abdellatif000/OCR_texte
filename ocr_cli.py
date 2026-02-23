import argparse
import sys
from pathlib import Path

from docx import Document
from PIL import Image
import pypdfium2 as pdfium
import pytesseract


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="OCR d'images vers texte (ex: pages de livre)."
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Chemin vers une image ou un PDF",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Chemin du fichier de sortie (.txt ou .docx). Si absent, affiche dans le terminal.",
    )
    parser.add_argument(
        "-l",
        "--lang",
        default="fra+eng",
        help="Langues Tesseract (ex: fra, eng, fra+eng). Défaut: fra+eng",
    )
    parser.add_argument(
        "--psm",
        type=int,
        default=3,
        help="Page Segmentation Mode Tesseract (défaut: 3)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="DPI à injecter pour améliorer l'OCR (défaut: 300)",
    )
    return parser


def run_ocr(image_path: Path, lang: str, psm: int, dpi: int) -> str:
    if not image_path.exists() or not image_path.is_file():
        raise FileNotFoundError(f"Fichier introuvable: {image_path}")

    config = f"--oem 3 --psm {psm}"
    with Image.open(image_path) as img:
        img = img.convert("RGB")
        text = pytesseract.image_to_string(
            img,
            lang=lang,
            config=config,
        )
    return text


def run_ocr_pdf(pdf_path: Path, lang: str, psm: int, dpi: int) -> str:
    if not pdf_path.exists() or not pdf_path.is_file():
        raise FileNotFoundError(f"Fichier introuvable: {pdf_path}")

    config = f"--oem 3 --psm {psm}"
    pdf = pdfium.PdfDocument(str(pdf_path))
    pages_text: list[str] = []

    for index in range(len(pdf)):
        page = pdf[index]
        bitmap = page.render(scale=dpi / 72)
        pil_image = bitmap.to_pil().convert("RGB")
        text = pytesseract.image_to_string(
            pil_image,
            lang=lang,
            config=config,
        )
        pages_text.append(f"\n===== Page {index + 1} =====\n{text.strip()}\n")

    return "\n".join(pages_text).strip() + "\n"


def write_output(output_path: Path, text: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    suffix = output_path.suffix.lower()

    if suffix == ".txt":
        output_path.write_text(text, encoding="utf-8")
        return

    if suffix == ".docx":
        document = Document()
        for paragraph_text in text.split("\n\n"):
            cleaned_text = paragraph_text.strip()
            if cleaned_text:
                document.add_paragraph(cleaned_text)
        document.save(str(output_path))
        return

    raise ValueError("Format de sortie non supporté. Utilisez .txt ou .docx")


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        _ = pytesseract.get_tesseract_version()
    except Exception:
        print(
            "Erreur: Tesseract OCR n'est pas installé ou introuvable dans le PATH.\n"
            "Installez-le puis relancez la commande.\n"
            "Ubuntu: sudo apt update && sudo apt install -y tesseract-ocr tesseract-ocr-fra",
            file=sys.stderr,
        )
        return 2

    try:
        extension = args.input.suffix.lower()
        if extension == ".pdf":
            text = run_ocr_pdf(args.input, args.lang, args.psm, args.dpi)
        else:
            text = run_ocr(args.input, args.lang, args.psm, args.dpi)
    except Exception as exc:
        print(f"Erreur OCR: {exc}", file=sys.stderr)
        return 1

    if args.output:
        try:
            write_output(args.output, text)
        except Exception as exc:
            print(f"Erreur sortie: {exc}", file=sys.stderr)
            return 1
        print(f"Texte OCR sauvegardé dans: {args.output}")
    else:
        print(text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
