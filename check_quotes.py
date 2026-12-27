"""Compare every quote in rules.toml with a PDF of AFI 36-2406.

    python check_quotes.py afi36-2406.pdf

Needs pdftotext (poppler-utils). A quote that is gone means the rule changed.
A quote that moved means its paragraph number did.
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


def pdf_text(path, *options):
    result = subprocess.run(["pdftotext", *options, path, "-"], capture_output=True, text=True, check=True)
    lines = result.stdout.splitlines()
    # Running heads fall in the middle of paragraphs.
    return "\n".join(l for l in lines if not re.search(r"^\s*\d*\s*AFI\s?36-2406 .*\d{4}\s*\d*\s*$", l))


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
            yield rule["id"], rule["cite"], rule["quote"]
    for block in rules["blocks"]:
        if block["kind"] == "area":
            yield block["id"], block["cite"], block["summary"]
        for quality in block.get("qualities", []):
            # The AFI prints "manages relationship".
            yield quality["name"], "Table 2.2", quality["definition"].rstrip(".s")


def main(pdf):
    rules = tomllib.loads(Path(__file__).with_name("rules.toml").read_text(encoding="utf-8"))
    layout, flow = pdf_text(pdf, "-layout"), pdf_text(pdf)
    whole = plain(layout) + plain(flow)
    numbered = paragraphs(layout)
    problems = total = 0
    for name, cite, quote in quotes(rules):
        total += 1
        wanted = plain(quote)
        number = re.match(r"Para (\S+)$", cite)
        if wanted not in whole:
            print(f"GONE   {name} ({cite}): {quote}")
        elif number and wanted not in numbered.get(number[1], ""):
            print(f"MOVED  {name}: not in {cite}")
        else:
            continue
        problems += 1
    print(f"{total - problems} of {total} quotes match.")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
