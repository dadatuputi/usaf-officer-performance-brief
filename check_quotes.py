"""Compare every quote in rules.toml with a PDF of AFI 36-2406.

    python check_quotes.py afi36-2406.pdf

Needs pdftotext (poppler-utils). A quote that is gone means the rule changed.
A quote that moved means its paragraph number did.
A wrong page breaks the link to the PDF.
"""
import re
import subprocess
import sys
import tomllib
from pathlib import Path


def plain(text):
    """Lower case, straight quotes, no spaces: line breaks and columns vary."""
    text = text.lower()
    for old, new in {"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-"}.items():
        text = text.replace(old, new)
    return re.sub(r"\s+", "", text)


def pdf_pages(path, *options):
    result = subprocess.run(["pdftotext", *options, path, "-"], capture_output=True, text=True, check=True)
    # Running heads fall in the middle of paragraphs.
    head = re.compile(r"^\s*\d*\s*AFI\s?36-2406 .*\d{4}\s*\d*\s*$")
    return ["\n".join(line for line in page.splitlines() if not head.search(line)) for page in result.stdout.split("\f")]


def paragraphs(text):
    """Map each paragraph number to its text, over every place it appears."""
    found = {}
    number = None
    for line in text.splitlines():
        start = re.match(r"\s*(?:\((?:Added|Revised)\)\s*)?(\d+(?:\.\d+)+)\.?(?:\s|$)", line)
        if start:
            number = start[1]
        if number:
            found[number] = found.get(number, "") + line + "\n"
    return {key: plain(value) for key, value in found.items()}


def quotes(rules):
    for rule in rules["rules"]:
        if rule["kind"] == "rule":
            yield rule["id"], rule["cite"], rule["quote"], rule["page"]
    for block in rules["blocks"]:
        if block["kind"] == "area":
            yield block["id"], block["cite"], block["summary"], block["page"]
        for quality in block.get("qualities", []):
            # The AFI prints "manages relationship".
            yield quality["name"], "Table 2.2", quality["definition"].rstrip(".s"), quality["page"]


def main(pdf):
    rules = tomllib.loads((Path(__file__).parent / "skills" / "write-opb" / "rules.toml").read_text(encoding="utf-8"))
    layout, flow = pdf_pages(pdf, "-layout"), pdf_pages(pdf)
    whole = plain("\n".join(layout)) + plain("\n".join(flow))
    numbered = paragraphs("\n".join(layout))
    pages = [(plain(a), plain(b)) for a, b in zip(layout, flow)]
    problems = total = 0
    for name, cite, quote, page in quotes(rules):
        total += 1
        wanted = plain(quote)
        number = re.match(r"Para (\S+)$", cite)
        if wanted not in whole:
            print(f"GONE   {name} ({cite}): {quote}")
        elif number and wanted not in numbered.get(number[1], ""):
            print(f"MOVED  {name}: not in {cite}")
        elif page not in (found := [n for n, texts in enumerate(pages, 1) if any(wanted in text for text in texts)]):
            print(f"PAGE   {name} ({cite}): now on page {' or '.join(map(str, found))}, not {page}")
        else:
            continue
        problems += 1
    print(f"{total - problems} of {total} quotes match.")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
