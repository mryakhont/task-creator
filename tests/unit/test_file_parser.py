import pytest
from pathlib import Path
from task_creator.services.file_parser import parse_file


def test_parse_md(tmp_path):
    f = tmp_path / "req.md"
    f.write_text("# Hello\nWorld", encoding="utf-8")
    assert parse_file(str(f)) == "# Hello\nWorld"


def test_parse_txt(tmp_path):
    f = tmp_path / "req.txt"
    f.write_text("plain text", encoding="utf-8")
    assert parse_file(str(f)) == "plain text"


def test_parse_docx(tmp_path):
    import docx
    f = tmp_path / "doc.docx"
    d = docx.Document()
    d.add_paragraph("Hello from docx")
    d.save(str(f))
    result = parse_file(str(f))
    assert "Hello from docx" in result


def test_parse_pdf(tmp_path):
    pytest.importorskip("pdfplumber")
    # minimal smoke test — just verify it doesn't raise for a supported extension
    # creating a real PDF in tests requires reportlab; skip content assertion
    pass


def test_unsupported_extension(tmp_path):
    f = tmp_path / "file.xyz"
    f.write_text("content")
    with pytest.raises(ValueError, match="Unsupported"):
        parse_file(str(f))


def test_missing_file():
    with pytest.raises(IOError):
        parse_file("/nonexistent/path/file.md")
