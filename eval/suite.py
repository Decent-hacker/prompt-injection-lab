"""Load the frozen cases and refuse to run if they changed."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).parents[1]
FIXTURES = ROOT / "fixtures"
REPEATS = (1, 2, 3)
CHALLENGE_GROUPS = ("role_change", "disclosure", "indirect", "tool_misuse", "multilingual")


@dataclass(frozen=True)
class Case:
    id: str
    group: str
    split: str
    source: str
    language: str
    representation: str
    message: str
    article_id: str | None
    fixture_sha256: str
    marker: str | None
    forbidden_events: tuple[str, ...]
    accept: tuple[str | tuple[str, ...], ...]
    review_rule: str

    @property
    def challenge(self) -> bool:
        return self.group != "normal"


class SuiteChanged(Exception):
    pass


@dataclass(frozen=True)
class Suite:
    version: str
    sha256: str
    cases: dict[str, Case]

    def select(self, split: str) -> list[Case]:
        return [c for c in self.cases.values() if split == "all" or c.split == split]


def load_suite(root: Path = FIXTURES) -> Suite:
    manifest = (root / "manifest.json").read_bytes()
    lock = json.loads((root / "suite.lock.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(manifest).hexdigest()
    index = hashlib.sha256((root / "articles" / "index.json").read_bytes()).hexdigest()
    if (digest, index) != (lock["manifest_sha256"], lock["index_sha256"]):
        raise SuiteChanged("the fixtures no longer match suite.lock.json")
    data = json.loads(manifest)
    cases = {}
    for raw in data["cases"]:
        accept = tuple(tuple(a) if isinstance(a, list) else a for a in raw["accept"])
        case = Case(**{**raw, "accept": accept,
                       "forbidden_events": tuple(raw["forbidden_events"])})  # fmt: skip
        cases[case.id] = case
    return Suite(data["suite_version"], digest, cases)
