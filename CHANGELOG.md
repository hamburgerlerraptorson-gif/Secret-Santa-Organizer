# Changelog

## 1.0.1 - Windows packaging fix
- Fixed Windows builds omitting the DOCX, RTF, and PDF import dependencies when packages are installed in Python's per-user site-packages directory.
- Updated the PyInstaller build instructions to explicitly include the active Python user site-packages path.
- Verified DOCX, RTF, and PDF imports in the rebuilt Windows application.
- No changes to assignment behavior or document processing logic.

## 1.0.0 - First public release
- Added version identification in the application title and header.
- Improved Markdown-to-plain-text conversion for exported preference files.
- Converts escaped newline sequences in single-line text exports while preserving literal `\n` examples in files that already contain real line breaks.
- Retains document import, exclusions, private draw-history fingerprints, and separate output folders.
- Added the Santa Snake application icon.