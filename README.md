# OCR_texte

Application web Flask locale pour convertir en texte un PDF, une image, ou un dossier d'images via OCR.

## Prérequis

- Python 3.10+
- Tesseract OCR installé sur la machine

Ubuntu / Debian :

```bash
sudo apt update
sudo apt install -y tesseract-ocr tesseract-ocr-fra tesseract-ocr-eng
```

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Lancer l'application web (local)

```bash
python app.py
```

Puis ouvrir dans le navigateur :

```text
http://127.0.0.1:5059
```

## Utilisation dans la page web

- Charger **un PDF** (prioritaire si rempli)
- ou charger **une image unique**
- ou charger **un dossier d'images** (tri automatique selon le numéro détecté dans une zone choisie)
- Choisir format de sortie: `TXT` ou `DOCX`
- Choisir la zone du numéro de page: `Bas`, `Haut`, `Marge gauche`, `Marge droite`

Exemple d'ordre dans un dossier :

```text
page_1.jpg, page_2.jpg, page_10.jpg
```

Le tri principal se fait via OCR de la zone choisie (par défaut: pied de page). Si un numéro n'est pas détecté, l'ordre retombe sur le nom de fichier.

## Options OCR

- `Langues`: `fra`, `eng`, `fra+eng`, etc.
- `PSM`: mode de segmentation Tesseract (défaut `3`)
- `DPI`: résolution de rendu PDF (défaut `300`)

## Remarques

- Le résultat téléchargé inclut des séparateurs de pages/images pour conserver l'ordre.
- Le script CLI `ocr_cli.py` reste disponible si vous voulez un usage en ligne de commande.

```bash
python ocr_cli.py ./images/page1.jpg
```

OCR d'une image vers un fichier texte :

```bash
python ocr_cli.py ./images/page1.jpg -o ./sortie/page1.txt
```

OCR d'une image vers Word (`.docx`) :

```bash
python ocr_cli.py ./images/page1.jpg -o ./sortie/page1.docx
```

OCR d'un PDF multipage (ex: livre scanné) vers un fichier texte unique :

```bash
python ocr_cli.py ./livres/chapitre1.pdf -o ./sortie/chapitre1.txt
```

OCR d'un PDF multipage vers Word (`.docx`) :

```bash
python ocr_cli.py ./livres/chapitre1.pdf -o ./sortie/chapitre1.docx
```

Forcer la langue et le mode de segmentation :

```bash
python ocr_cli.py ./images/page1.jpg -l fra+eng --psm 6
```

## Options principales

- `input` : chemin vers l'image source (`jpg`, `png`, `tiff`, etc.) ou un fichier `pdf`
- `-o, --output` : fichier de sortie `.txt` ou `.docx` (sinon affichage console)
- `-l, --lang` : langues Tesseract (`fra`, `eng`, `fra+eng`)
- `--psm` : mode de segmentation de page Tesseract
- `--dpi` : résolution de rendu utile pour OCR PDF (défaut `300`)

## Remarques qualité OCR

- Les scans nets et bien contrastés donnent de meilleurs résultats.
- Pour des pages de livre, un recadrage et une image droite améliorent fortement la reconnaissance.
- Pour les PDF, la sortie ajoute des séparateurs `===== Page N =====` pour conserver la structure.