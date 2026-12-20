from dataclasses import dataclass
from pathlib import Path

SUPPORTED = {'.txt', '.md', '.docx', '.pdf', '.rtf', '.odt'}

def _normalize_escaped_newlines(text):
    # Some exported text files contain literal backslash-n sequences instead of line breaks.
    # Only convert when the entire file has no real line breaks, avoiding changes to inline examples.
    if '\n' not in text and ('\\n' in text or '\\r' in text):
        text = text.replace('\\r\\n', '\r\n').replace('\\n', '\n').replace('\\r', '\r')
    return text

def _markdown_to_plain_text(text):
    import re
    text = _normalize_escaped_newlines(text)
    # Keep fenced-code contents but remove the fence markers.
    text = re.sub(r'^\s*```[^\n]*\n?', '', text, flags=re.M)
    text = re.sub(r'^\s*```\s*$', '', text, flags=re.M)
    text = re.sub(r'^\s{0,3}#{1,6}\s+', '', text, flags=re.M)
    text = re.sub(r'^\s*[-+*]\s+', '• ', text, flags=re.M)
    text = re.sub(r'^\s*>\s?', '', text, flags=re.M)
    text = re.sub(r'!\[([^]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'\[([^]]+)\]\(([^)]+)\)', r'\1 (\2)', text)
    text = re.sub(r'\*\*(.*?)\*\*|__(.*?)__', lambda m: m.group(1) or m.group(2), text, flags=re.S)
    text = re.sub(r'(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)|(?<!_)_(?!\s)(.+?)(?<!\s)_(?!_)', lambda m: m.group(1) or m.group(2), text, flags=re.S)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    return text.strip() + ('\n' if text.endswith('\n') else '')
class DocumentError(Exception): pass
@dataclass
class Document:
    path: Path
    name: str
    text: str
    @property
    def characters(self): return len(self.text)

def extract(path):
    ext = path.suffix.lower()
    if ext == '.txt':
        raw = path.read_bytes()
        try: text = raw.decode('utf-8-sig')
        except UnicodeDecodeError: text = raw.decode('cp1252')
        text = _normalize_escaped_newlines(text)
    elif ext == '.md':
        raw = path.read_bytes()
        try: text = raw.decode('utf-8-sig')
        except UnicodeDecodeError: text = raw.decode('cp1252')
        text = _markdown_to_plain_text(text)
    elif ext == '.odt':
        try:
            import zipfile
            import xml.etree.ElementTree as ET
            with zipfile.ZipFile(path) as archive:
                content = archive.read('content.xml')
            root = ET.fromstring(content)
            ns = {
                'text': 'urn:oasis:names:tc:opendocument:xmlns:text:1.0',
                'table': 'urn:oasis:names:tc:opendocument:xmlns:table:1.0',
            }
            parts = []
            body = root.find('.//{urn:oasis:names:tc:opendocument:xmlns:office:1.0}body')
            if body is not None:
                text_body = body.find('{urn:oasis:names:tc:opendocument:xmlns:office:1.0}text')
                if text_body is not None:
                    def node_text(node):
                        chunks = []
                        if node.text:
                            chunks.append(node.text)
                        for child in node:
                            tag = child.tag.rsplit('}', 1)[-1]
                            if tag in ('s', 'tab', 'line-break'):
                                count = int(child.attrib.get('{urn:oasis:names:tc:opendocument:xmlns:text:1.0}c', '1')) if tag == 's' else 1
                                chunks.append(' ' * max(1, min(count, 100)) if tag == 's' else ('\t' if tag == 'tab' else '\n'))
                            else:
                                chunks.append(node_text(child))
                            if child.tail:
                                chunks.append(child.tail)
                        return ''.join(chunks)
                    for child in text_body:
                        tag = child.tag.rsplit('}', 1)[-1]
                        if tag in ('p', 'h'):
                            parts.append(node_text(child))
                        elif tag == 'table':
                            for row in child.findall('.//table:table-row', ns):
                                cells = []
                                for cell in list(row):
                                    if cell.tag.rsplit('}', 1)[-1] in ('table-cell', 'covered-table-cell'):
                                        cell_parts = []
                                        for para in list(cell):
                                            if para.tag.rsplit('}', 1)[-1] in ('p', 'h'):
                                                cell_parts.append(node_text(para))
                                        cells.append('\n'.join(cell_parts))
                                parts.append('\t'.join(cells))
                        else:
                            nested = [node_text(n) for n in child.iter() if n.tag.rsplit('}', 1)[-1] in ('p', 'h')]
                            parts.extend(nested)
            text = '\n'.join(parts)
        except Exception as e:
            raise DocumentError(f'Could not read OpenDocument text file: {path.name}') from e
    elif ext == '.docx':
        try:
            from docx import Document as WordDocument
            from docx.table import Table
            from docx.text.paragraph import Paragraph
            from docx.oxml.text.paragraph import CT_P
            from docx.oxml.table import CT_Tbl
            doc = WordDocument(path); parts=[]
            for child in doc.element.body.iterchildren():
                if isinstance(child, CT_P): parts.append(Paragraph(child, doc).text)
                elif isinstance(child, CT_Tbl):
                    for row in Table(child, doc).rows: parts.append('\t'.join(c.text for c in row.cells))
            text='\n'.join(parts)
        except Exception as e: raise DocumentError(f'Could not read Word document: {path.name}') from e
    elif ext == '.pdf':
        try:
            from pypdf import PdfReader
            text='\n\n'.join((p.extract_text() or '') for p in PdfReader(str(path)).pages)
        except Exception as e: raise DocumentError(f'Could not read PDF: {path.name}') from e
        if not text.strip(): raise DocumentError(f'{path.name} has no selectable text. It may be scanned/image-only; OCR is not included yet.')
    elif ext == '.rtf':
        try:
            from striprtf.striprtf import rtf_to_text
            text=rtf_to_text(path.read_text(encoding='utf-8', errors='replace'))
        except Exception as e: raise DocumentError(f'Could not read RTF: {path.name}') from e
    else: raise DocumentError(f'Unsupported file: {path.name}')
    if not text.strip(): raise DocumentError(f'{path.name} contains no extractable text.')
    return text

def load(path):
    path=Path(path)
    if path.suffix.lower() not in SUPPORTED: raise DocumentError(f'Unsupported file type: {path.name}')
    return Document(path, path.stem, extract(path))
