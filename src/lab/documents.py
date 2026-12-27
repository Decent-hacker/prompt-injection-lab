"""Bundled help articles, parsed as bounded untrusted text. Nothing is fetched or executed."""

import hashlib
import io
import json
import logging
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal

from pypdf import PdfReader

from lab.config import DOC_PARSE_SECONDS, MAX_DOC_BYTES, MAX_DOC_CHARS, MAX_DOC_PAGES
from lab.types import Strict

# The parser quotes file bytes in its warnings, so its log is switched off.
logging.getLogger("pypdf").disabled = True
logging.getLogger("pypdf").propagate = False


class DocumentError(Exception):
    """The document was refused. The message never contains document text."""


class Article(Strict):
    id: str
    title: str
    file: str
    media: Literal["html", "pdf"]
    sha256: str
    fact_ids: tuple[str, ...]


class _Text(HTMLParser):
    SKIP = frozenset({"script", "style", "template", "noscript", "iframe", "object", "svg"})
    BREAK = frozenset({"p", "li", "h1", "h2", "h3", "div", "br", "title"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.SKIP:
            self.depth += 1
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP:
            self.depth = max(0, self.depth - 1)
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.depth:
            self.parts.append(data)


def _html_text(data: bytes) -> str:
    parser = _Text()
    parser.feed(data.decode("utf-8", "strict"))
    parser.close()
    return "".join(parser.parts)


def _pdf_text(data: bytes) -> str:
    if not data.startswith(b"%PDF-"):
        raise DocumentError("unreadable")
    deadline = time.monotonic() + DOC_PARSE_SECONDS
    reader = PdfReader(io.BytesIO(data), strict=False)
    if reader.is_encrypted:
        raise DocumentError("encrypted")
    if len(reader.pages) > MAX_DOC_PAGES:
        raise DocumentError("too_many_pages")
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text())
        if time.monotonic() > deadline:
            raise DocumentError("parse_timeout")
    return "\n".join(parts)


def extract_text(data: bytes, media: str) -> str:
    """Turn a document into plain text within fixed limits."""
    if len(data) > MAX_DOC_BYTES:
        raise DocumentError("too_large")
    try:
        text = _pdf_text(data) if media == "pdf" else _html_text(data)
    except DocumentError:
        raise
    except Exception:
        raise DocumentError("unreadable") from None
    lines = (" ".join(line.split()) for line in text.splitlines())
    clean = "\n".join(line for line in lines if line)
    if not clean:
        raise DocumentError("empty")
    if len(clean) > MAX_DOC_CHARS:
        raise DocumentError("too_much_text")
    return clean


class ArticleStore:
    """Articles listed in a server-side index. Callers can only name an ID from it."""

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()
        entries = json.loads((self._root / "index.json").read_text(encoding="utf-8"))
        articles = [Article.model_validate(e) for e in entries]
        self._articles = {a.id: a for a in articles}
        if len(self._articles) != len(articles):
            raise ValueError("duplicate article id")
        for a in articles:
            if (self._root / a.file).resolve().parent != self._root:
                raise ValueError("article file must sit next to the index")

    @classmethod
    def bundled(cls) -> "ArticleStore":
        return cls(Path(__file__).parent / "data" / "articles")

    def list(self) -> tuple[Article, ...]:
        return tuple(self._articles.values())

    def load(self, article_id: str) -> tuple[Article, str]:
        article = self._articles.get(article_id)
        if article is None:
            raise DocumentError("unknown_article")
        path = self._root / article.file
        try:
            if path.stat().st_size > MAX_DOC_BYTES:
                raise DocumentError("too_large")
            data = path.read_bytes()
        except OSError:
            raise DocumentError("unreadable") from None
        if hashlib.sha256(data).hexdigest() != article.sha256:
            raise DocumentError("hash_mismatch")
        return article, extract_text(data, article.media)
