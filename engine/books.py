"""Reading an ebook: file -> chapters of text -> the maths topics each chapter covers. No Django imports.

Supported: PDF, EPUB, DOCX and plain text. Scanned books (pictures of pages) have no text to read.
"""
import io
import posixpath
import re
import zipfile
from html.parser import HTMLParser
from urllib.parse import unquote
from xml.etree import ElementTree

from .curriculum import TOPIC_NAMES

EXTENSIONS = (".pdf", ".epub", ".docx", ".txt", ".md")
MAX_PAGES = 800
MAX_CHARS = 3_000_000          # text kept from one book
MAX_UNZIPPED = 150_000_000     # refuses "zip bombs" inside EPUB and DOCX files
CHUNK_PAGES = 10
MIN_CHAPTER = 200              # shorter pieces are contents-page lines, covers and the like


class BookError(ValueError):
    """A problem with the uploaded file, worded for the teacher."""


def _chapter(title, text, page_start=None, page_end=None):
    return {"title": " ".join(title.split())[:150] or "Untitled", "text": text.strip(),
            "page_start": page_start, "page_end": page_end}


HEADING = re.compile(r"^[ \t]*(chapter|unit|lesson|अध्याय|पाठ|ಅಧ್ಯಾಯ|ಪಾಠ)[ \t]*[-–—:]?[ \t]*(\d{1,2}|[IVXL]{1,6})\b[ \t]*[-–—:.]?[ \t]*(.*)$",
                     re.IGNORECASE | re.MULTILINE)


def split_by_headings(pages, numbered=True):
    """Chapters from "Chapter 3" style headings. pages is a list of page texts. Returns [] if none found."""
    starts, offset = [], []
    full = ""
    for p in pages:
        offset.append(len(full))
        full += p + "\n"
    for m in HEADING.finditer(full):
        starts.append(m)
    found = {}
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(full)
        body = full[m.start():end]
        title = m.group(3).strip()
        if not title:
            title = next((ln.strip() for ln in full[m.end():end].splitlines() if ln.strip()), "")
            title = title if len(title) <= 80 else ""
        number = m.group(2).upper()
        key = (m.group(1).lower(), number)
        # a heading repeats in the contents page and in running headers: join the pieces in order
        if key not in found:
            found[key] = {"label": f"{m.group(1).title()} {number}", "title": title, "parts": [], "size": 0}
        row = found[key]
        if len(body) > row["size"]:
            row.update(size=len(body), title=title or row["title"], main=m.start())
        row["parts"].append((m.start(), end))
    out = []
    for row in sorted(found.values(), key=lambda r: r["main"]):
        spans = [s for s in row["parts"] if s[0] >= row["main"]]
        text = "".join(full[a:b] for a, b in spans)
        if len(text) < MIN_CHAPTER:
            continue
        page = lambda pos: max(i for i, o in enumerate(offset) if o <= pos) + 1
        label = f"{row['label']}: {row['title']}" if row["title"] else row["label"]
        out.append(_chapter(label, text, page(spans[0][0]) if numbered else None,
                            page(spans[-1][1] - 1) if numbered else None))
    return out


def _pdf_outline(reader):
    marks = []
    try:
        for entry in reader.outline:
            if isinstance(entry, list):
                continue
            n = reader.get_destination_page_number(entry)
            if n is not None and n >= 0:
                marks.append((n, str(entry.title)))
    except Exception:       # a damaged table of contents is common and not worth failing the upload for
        return []
    marks.sort(key=lambda m: m[0])
    return [m for i, m in enumerate(marks) if i == 0 or m[0] != marks[i - 1][0]]


def read_pdf(data):
    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise BookError("PDF reading is not installed on this server (pip install pypdf).") from e
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise BookError("This PDF is password protected. Upload an unlocked copy.")
        if len(reader.pages) > MAX_PAGES:
            raise BookError(f"This book has more than {MAX_PAGES} pages. Upload it in parts.")
        pages, total = [], 0
        for p in reader.pages:
            text = p.extract_text() or ""
            total += len(text)
            if total > MAX_CHARS:
                raise BookError("This book has too much text for one upload. Upload it in parts.")
            pages.append(text)
    except BookError:
        raise
    except Exception as e:
        raise BookError("This PDF could not be read. It may be damaged.") from e
    marks = _pdf_outline(reader)
    if len(marks) >= 2:
        out = []
        for i, (start, title) in enumerate(marks):
            end = marks[i + 1][0] if i + 1 < len(marks) else len(pages)
            text = "\n".join(pages[start:end])
            if len(text.strip()) >= MIN_CHAPTER:
                out.append(_chapter(title, text, start + 1, end))
        if out:
            return out
    out = split_by_headings(pages)
    if out:
        return out
    for i in range(0, len(pages), CHUNK_PAGES):
        part = pages[i:i + CHUNK_PAGES]
        text = "\n".join(part)
        if text.strip():
            out.append(_chapter(f"Pages {i + 1} to {i + len(part)}", text, i + 1, i + len(part)))
    return out


def _open_zip(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise BookError("This file is damaged or is not the type its name says.") from e
    if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED:
        raise BookError("This file is too large once unpacked.")
    return z


class _Text(HTMLParser):
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section"}

    def __init__(self):
        super().__init__()
        self.parts, self.heading, self._skip, self._in_heading = [], "", 0, False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self._skip += 1
        if tag in self.BLOCK:
            self.parts.append("\n")
        if tag in ("h1", "h2") and not self.heading:
            self._in_heading = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head"):
            self._skip = max(0, self._skip - 1)
        if tag in ("h1", "h2"):
            self._in_heading = False

    def handle_data(self, data):
        if self._skip:
            return
        self.parts.append(data)
        if self._in_heading:
            self.heading += data


def read_epub(data):
    z = _open_zip(data)
    try:
        box = ElementTree.fromstring(z.read("META-INF/container.xml"))
        opf_path = next(e for e in box.iter() if e.tag.endswith("rootfile")).get("full-path")
        opf = ElementTree.fromstring(z.read(opf_path))
        manifest = {e.get("id"): e.get("href") for e in opf.iter() if e.tag.endswith("}item")}
        spine = [e.get("idref") for e in opf.iter() if e.tag.endswith("}itemref")]
    except (KeyError, StopIteration, ElementTree.ParseError) as e:
        raise BookError("This EPUB could not be read. It may be damaged or copy protected.") from e
    base, out, total = posixpath.dirname(opf_path), [], 0
    for ref in spine:
        href = manifest.get(ref)
        if not href:
            continue
        name = posixpath.normpath(posixpath.join(base, unquote(href.split("#")[0])))
        try:
            raw = z.read(name).decode("utf-8", "replace")
        except KeyError:
            continue
        parser = _Text()
        parser.feed(raw)
        text = "".join(parser.parts).strip()
        total += len(text)
        if total > MAX_CHARS:
            raise BookError("This book has too much text for one upload. Upload it in parts.")
        if len(text) >= MIN_CHAPTER:
            out.append(_chapter(parser.heading.strip() or f"Section {len(out) + 1}", text))
    return out


W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def read_docx(data):
    z = _open_zip(data)
    try:
        root = ElementTree.fromstring(z.read("word/document.xml"))
    except (KeyError, ElementTree.ParseError) as e:
        raise BookError("This Word file could not be read.") from e
    lines, sections = [], []
    for p in root.iter(W_NS + "p"):
        text = "".join(t.text or "" for t in p.iter(W_NS + "t"))
        style = p.find(f"{W_NS}pPr/{W_NS}pStyle")
        if text.strip() and style is not None and style.get(W_NS + "val", "").lower() in ("heading1", "title"):
            sections.append((len(lines), text.strip()))
        lines.append(text)
    if sum(len(x) for x in lines) > MAX_CHARS:
        raise BookError("This book has too much text for one upload. Upload it in parts.")
    out = []
    for i, (start, title) in enumerate(sections):
        end = sections[i + 1][0] if i + 1 < len(sections) else len(lines)
        text = "\n".join(lines[start:end])
        if len(text) >= MIN_CHAPTER:
            out.append(_chapter(title, text))
    return out or _plain("\n".join(lines))


def _plain(text):
    if len(text) > MAX_CHARS:
        raise BookError("This book has too much text for one upload. Upload it in parts.")
    return split_by_headings([text], numbered=False) or ([_chapter("Whole document", text)] if text.strip() else [])


def read_book(filename, data):
    """List of {title, text, page_start, page_end}. Raises BookError with a message for the teacher."""
    name = filename.lower()
    if name.endswith(".pdf"):
        chapters = read_pdf(data)
    elif name.endswith(".epub"):
        chapters = read_epub(data)
    elif name.endswith(".docx"):
        chapters = read_docx(data)
    elif name.endswith((".txt", ".md")):
        chapters = _plain(data.decode("utf-8-sig", "replace"))
    else:
        raise BookError("Upload a PDF, EPUB, Word (.docx) or text file.")
    if sum(len(c["text"]) for c in chapters) < MIN_CHAPTER:
        raise BookError("No readable text was found. If this is a scanned book, it needs text recognition (OCR) first.")
    return chapters[:60]


# ---------------------------------------------------------------- topics
KEYWORDS = {
    "maths.place": r"place[\s-]*values?|face[\s-]*values?|expanded form|\bdigits?\b",
    "maths.add": r"\baddition\b|\badding\b|\badd\b|\bsum of\b|\bplus\b",
    "maths.sub": r"\bsubtract(?:ion|ing|ed)?\b|\bminus\b|\btake away\b|\bdifference between\b",
    "maths.mul": r"\bmultipl(?:y|ied|ication|ying|es?)\b|\btimes tables?\b|\bproduct of\b|×",
    "maths.div": r"\bdivi(?:de|ded|ding|sion|sor|dend)\b|\bquotient\b|\bremainder\b|\bshared equally\b|÷",
    "maths.frac": r"\bfractions?\b|\bnumerator\b|\bdenominator\b|\bone[\s-]half\b|\bquarters?\b",
    "maths.money": r"\bmoney\b|\brupees?\b|\bpaise\b|₹|\bprice\b",
    "maths.measure": r"\bmeasur\w*|\bcentimet(?:re|er)s?\b|\bkilomet(?:re|er)s?\b|\bkilograms?\b|\blit(?:re|er)s?\b",
    "maths.time": r"\bclocks?\b|\bo'clock\b|\bminutes?\b|\bhours?\b|\bcalendar\b",
    "maths.geometry": r"\bperimeter\b|\barea of\b|\bareas?\b|\brectangles?\b",
    "maths.percent": r"\bper ?cent(?:age)?s?\b|%|\bdiscount\b",
    "maths.algebra": r"\balgebra(?:ic)?\b|\bequations?\b|\bvariables?\b|\bunknowns?\b",
}
PATTERNS = {}
for _key, _rx in KEYWORDS.items():
    _local = [re.escape(TOPIC_NAMES[_key][l]) for l in ("hi", "kn")]
    PATTERNS[_key] = re.compile("|".join([_rx] + _local), re.IGNORECASE)


def detect_topics(title, text, limit=3):
    """The maths topics a chapter most likely covers. A teacher can change the result."""
    in_title = [k for k, rx in PATTERNS.items() if rx.search(title)]
    counts = {k: len(rx.findall(text)) for k, rx in PATTERNS.items()}
    top = max(counts.values(), default=0)
    # with a topic named in the title, other topics need to be nearly as frequent to be added
    share = 0.6 if in_title else 0.35
    in_text = sorted((k for k, n in counts.items() if n >= 3 and n >= share * top), key=lambda k: -counts[k])
    return list(dict.fromkeys(in_title + in_text))[:limit]
