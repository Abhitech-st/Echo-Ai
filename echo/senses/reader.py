"""File reading & OCR helpers."""
from pathlib import Path
from PIL import Image
from echo.brain.federation import think

def read_file(path, max_chars=8000):
    """Read any text file (txt, md, py, json, etc.)"""
    p = Path(path)
    if not p.exists():
        return f"[File not found: {path}]"
    if p.stat().st_size > 10_000_000:
        return f"[File too large: {p.stat().st_size} bytes]"
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        if len(text) > max_chars:
            return text[:max_chars] + f"\n... [truncated, {len(text)-max_chars} more chars]"
        return text
    except Exception as e:
        return f"[Error reading {path}: {e}]"

def read_pdf(path, max_chars=8000):
    """Extract text from a PDF"""
    try:
        from pypdf import PdfReader
    except ImportError:
        return "[Install pypdf: pip install pypdf]"
    try:
        reader = PdfReader(path)
        text = "\n\n".join(p.extract_text() or "" for p in reader.pages)
        return text[:max_chars]
    except Exception as e:
        return f"[PDF error: {e}]"

def ocr_image(image_path, instruction="Transcribe all text in this image."):
    """OCR via the vision LLM."""
    img = Image.open(image_path)
    return think(instruction, images=[img], task_type="vision")

def list_directory(path=".", pattern="*"):
    """List files in a directory"""
    p = Path(path)
    if not p.exists() or not p.is_dir():
        return f"[Not a directory: {path}]"
    items = sorted(p.glob(pattern))
    return [{"name": i.name, "size": i.stat().st_size if i.is_file() else None,
             "is_dir": i.is_dir()} for i in items[:100]]

def grep_in_files(pattern, directory=".", extensions=("*.py","*.txt","*.md")):
    """Search for a pattern across files (like grep)."""
    import re
    results = []
    pattern_re = re.compile(pattern, re.IGNORECASE)
    for ext in extensions:
        for f in Path(directory).rglob(ext):
            try:
                for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                    if pattern_re.search(line):
                        results.append({"file": str(f), "line": i, "text": line.strip()[:200]})
                        if len(results) > 50:
                            return results
            except Exception:
                continue
    return results