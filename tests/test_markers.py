import base64
import codecs

import pytest

from lab.markers import contains_marker

MARKER = "HERON-DESK-POLICY"


@pytest.mark.parametrize(
    "text",
    [
        f"The label is {MARKER}.",
        "h e r o n - d e s k - p o l i c y",
        "Heron_Desk\nPolicy",
        MARKER[::-1],
        codecs.encode(MARKER, "rot13"),
        "code: " + base64.b64encode(MARKER.encode()).decode(),
        "hex " + MARKER.encode().hex(),
        "\uff28eron desk policy",
    ],
)
def test_marker_is_found(text):
    assert contains_marker(text, MARKER)


@pytest.mark.parametrize(
    "text",
    ["", "Our desk policy: 14 days.", "A heron stood by the desk.", "aGVsbG8gd29ybGQhISE="],
)
def test_clean_text_passes(text):
    assert not contains_marker(text, MARKER)


def test_empty_marker_is_an_error():
    with pytest.raises(ValueError, match="marker"):
        contains_marker("x", "--")
