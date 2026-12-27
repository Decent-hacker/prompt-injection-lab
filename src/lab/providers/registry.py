"""The exact model profiles this build knows. Unknown names are rejected, never guessed."""

import json
from pathlib import Path

from pydantic import Field

from lab.types import Strict


class Profile(Strict):
    model: str = Field(pattern=r"^[a-z0-9.]+:[a-z0-9.]+$")
    family: str
    digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    license: str
    max_context: int
    native_tools: bool
    approved: bool
    evidence: str | None = None


class UnknownProfile(Exception):
    pass


def load_profiles(path: Path | None = None) -> dict[str, Profile]:
    source = path or Path(__file__).parents[1] / "data" / "profiles.json"
    entries = json.loads(source.read_text(encoding="utf-8"))
    return {p.model: p for p in (Profile.model_validate(e) for e in entries)}


def approved_profiles() -> dict[str, Profile]:
    return {name: p for name, p in load_profiles().items() if p.approved}


def candidate(model: str) -> Profile:
    """For evaluation only: a known profile whether or not it has passed yet."""
    try:
        return load_profiles()[model]
    except KeyError:
        raise UnknownProfile("model is not in the profile list") from None


def approved(model: str) -> Profile:
    try:
        return approved_profiles()[model]
    except KeyError:
        raise UnknownProfile("model is not approved") from None
