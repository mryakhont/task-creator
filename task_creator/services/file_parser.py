from pathlib import Path


def parse_file(file_path: str) -> str:
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext in (".md", ".txt"):
        try:
            return path.read_text(encoding="utf-8")
        except OSError as e:
            raise IOError(f"Cannot read file: {e}") from e

    elif ext == ".docx":
        try:
            import docx
            doc = docx.Document(str(path))
            return "\n".join(p.text for p in doc.paragraphs)
        except OSError as e:
            raise IOError(f"Cannot read file: {e}") from e

    elif ext == ".pdf":
        try:
            import pdfplumber
            pages = []
            with pdfplumber.open(str(path)) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        pages.append(text)
            return "\n".join(pages)
        except OSError as e:
            raise IOError(f"Cannot read file: {e}") from e

    else:
        raise ValueError(f"Unsupported file extension: {ext!r}")
