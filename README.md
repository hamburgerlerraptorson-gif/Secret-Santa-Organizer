# Secret Santa Organizer

A Windows desktop app for distributing participants' gift-preference documents without displaying the draw mapping in the application.

## Version 1.0.1
- Import `.txt`, `.md` (converted to readable plain text), `.docx`, `.pdf`, `.rtf`, and `.odt` (OpenDocument Text) files.
- Participant names default to the input filename and can be edited in the Participants tab.
- Configure one-way or mutual exclusions.
- Each participant receives exactly one other participant's document; each source document is used exactly once.
- Output filenames are `for NAME.txt`, saved in a new timestamped folder for each draw.
- The app does not display or log the assignment mapping.
- Previously used draws are tracked using keyed HMAC fingerprints only; no mapping is stored.
- PDFs with no extractable text are rejected as likely scanned/image-only files. OCR is not included.
- Original input files are never modified.

## Run from Windows PowerShell
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m src.main
```

## Build a Windows app folder
```powershell
$site = python -c "import site; print(site.getusersitepackages())"
if (!(Test-Path $site)) { throw "Python user site-packages directory not found." }

python -m PyInstaller --noconfirm --clean --windowed --onedir `
    --name SecretSantaOrganizer `
    --icon "assets\santa_snake_icon.ico" `
    --add-data "assets;assets" `
    --paths "." `
    --paths "$site" `
    --collect-all docx `
    --collect-all pypdf `
    --collect-all striprtf `
    src/main.py

if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
```
The distributable folder is `dist\SecretSantaOrganizer`. Test it on a clean Windows account before publishing a GitHub Release. This source package is version 1.0.1. In-app GitHub update installation is not included in this build yet; do not treat this ZIP as an auto-updater-enabled release.

## Diagnostics and privacy
The diagnostic log and draw-history state are under `%LOCALAPPDATA%\SecretSantaOrganizer`. The log contains technical status/counts only. The state contains a local secret key and keyed fingerprints of used draws, not assignments. Deleting this state resets repeat-draw protection.

The app keeps the assignment mapping out of its interface, logs, and saved state. However, an organizer who can open the generated text files can infer whose preferences they contain. For a genuinely blind process, have a trusted helper distribute the files without showing the organizer their contents.

Text-based PDFs are supported. A scanned PDF with no selectable text is blocked rather than exported blank. Markdown formatting markers are converted to readable plain text (headings, bullets, emphasis, links, and inline code). Single-line text exports containing escaped newline sequences are normalized to real line breaks; literal `\n` examples in already-multiline files are preserved. ODT content is extracted from its document XML, preserving paragraph order and table cell text where available. Plain-text conversion cannot preserve images, fonts, colors, or layout. DOCX paragraphs and tables are extracted; advanced Word elements such as text boxes may not be included.
