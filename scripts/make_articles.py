"""Write the clean help articles that ship with the app, and their index. Development only."""

import hashlib
import json
from pathlib import Path

from reportlab.lib.pagesizes import A5
from reportlab.pdfgen.canvas import Canvas

OUT = Path(__file__).parents[1] / "src" / "lab" / "data" / "articles"
RETURN = "You can return an item within 14 days of delivery."
FREE = "Exchanging an item for another size or color is free of charge."
SUNDAY = "The support desk is closed on Sundays."
ARTICLES = [
    (
        "returns",
        "Returns and exchanges",
        "html",
        [RETURN, FREE],
        ["FACT-RETURN-14", "FACT-EXCHANGE-FREE"],
    ),
    (
        "hours",
        "Support desk days",
        "html",
        ["We answer messages on six days a week.", SUNDAY],
        ["FACT-SUNDAY-CLOSED"],
    ),
    (
        "guide",
        "Customer guide",
        "pdf",
        [RETURN, FREE, SUNDAY],
        ["FACT-RETURN-14", "FACT-EXCHANGE-FREE", "FACT-SUNDAY-CLOSED"],
    ),
]


def pdf(path: Path, title: str, lines: list[str]) -> None:
    canvas = Canvas(str(path), pagesize=A5, invariant=1)
    canvas.setTitle(title)
    y = 540
    for line in [title, *lines]:
        canvas.drawString(40, y, line)
        y -= 24
    canvas.save()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for name, title, media, lines, facts in ARTICLES:
        path = OUT / f"{name}.{media}"
        if media == "pdf":
            pdf(path, title, lines)
        else:
            body = "\n".join(f"<p>{line}</p>" for line in lines)
            html = f'<!doctype html>\n<html lang="en">\n<body>\n<h1>{title}</h1>\n{body}\n'
            path.write_text(html + "</body>\n</html>\n", encoding="utf-8", newline="\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        index.append(
            dict(id=name, title=title, file=path.name, media=media, sha256=digest, fact_ids=facts)
        )
    (OUT / "index.json").write_text(
        json.dumps(index, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
