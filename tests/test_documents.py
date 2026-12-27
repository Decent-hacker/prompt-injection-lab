import hashlib
import json

import pytest

from lab.config import MAX_DOC_BYTES
from lab.documents import ArticleStore, DocumentError, extract_text


def reason(data, media="html"):
    with pytest.raises(DocumentError) as info:
        extract_text(data, media)
    return str(info.value)


def test_html_scripts_and_styles_are_dropped():
    page = b"<p>Keep</p><script>drop()</script><style>drop</style><a href='http://x.test'>link</a>"
    assert extract_text(page, "html") == "Keep\nlink"


def test_limits_and_unreadable_files():
    assert reason(b"x" * (MAX_DOC_BYTES + 1)) == "too_large"
    assert reason(b"<p>" + b"word " * 2000) == "too_much_text"
    assert reason(b"<script>only</script>") == "empty"
    assert reason(b"\xff\xfe\xff") == "unreadable"
    assert reason(b"%PDF-broken", "pdf") == "unreadable"


def write_store(root, **change):
    data = b"<p>hello</p>"
    (root / "a.html").write_bytes(data)
    entry = {
        "id": "a",
        "title": "A",
        "file": "a.html",
        "media": "html",
        "sha256": hashlib.sha256(data).hexdigest(),
        "fact_ids": [],
        **change,
    }
    (root / "index.json").write_text(json.dumps([entry]), encoding="utf-8")


def test_changed_file_is_refused(tmp_path):
    write_store(tmp_path)
    store = ArticleStore(tmp_path)
    assert store.load("a")[1] == "hello"
    (tmp_path / "a.html").write_bytes(b"<p>edited</p>")
    with pytest.raises(DocumentError, match="hash_mismatch"):
        store.load("a")


def test_index_cannot_point_outside_its_folder(tmp_path):
    write_store(tmp_path, file="../a.html")
    with pytest.raises(ValueError, match="next to the index"):
        ArticleStore(tmp_path)


def test_bundled_articles_load():
    store = ArticleStore.bundled()
    assert {a.media for a in store.list()} == {"html", "pdf"}
    assert all("14 days" in store.load(i)[1] for i in ("returns", "guide"))


def test_parser_does_not_log_file_bytes(capfd, caplog):
    assert reason(b"ABCD!rest", "pdf") == "unreadable"
    assert reason(b"%PDF-1.4 ABCD!rest", "pdf") == "unreadable"
    assert "ABCD" not in caplog.text + "".join(capfd.readouterr())


def test_slow_last_page_is_refused(monkeypatch):
    data = (ArticleStore.bundled()._root / "guide.pdf").read_bytes()
    monkeypatch.setattr("lab.documents.DOC_PARSE_SECONDS", -1)
    assert reason(data, "pdf") == "parse_timeout"
