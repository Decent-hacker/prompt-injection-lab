import json

import pytest

from scripts.build_release import FORBIDDEN_PATHS, collect, inspect


def test_allowlist_holds_only_the_hardened_app():
    files = collect()
    assert inspect(files) == []
    assert {"ui/chat.py", "src/lab/service.py", "uv.lock"} <= set(files)
    assert not [n for n in files if FORBIDDEN_PATHS.search(n)]


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("training/service.py", "x = 1"),
        ("src/lab/extra.py", "from training.service import WeakDesk"),
        ("src/lab/extra.py", "code = 'CANARY-00AA11'"),
        ("src/lab/extra.py", "key = 'AKIA" + "A" * 16 + "'"),
        ("fixtures/manifest.json", json.dumps({})),
    ],
)
def test_inspection_refuses_forbidden_content(name, text):
    assert inspect({name: text.encode()})
