"""Build the spreadsheet, the web page and the agent guide from rules.toml.

    pip install -r requirements.txt
    python build.py          # writes _site/
"""
import base64
import hashlib
import json
import re
import textwrap
import tomllib
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

import workbook

HERE = Path(__file__).parent
OUT = HERE / "_site"
GROUPS = ["Statements", "Duty description", "Stratification", "Mandatory comments", "Recommendations", "Leave out", "Get help"]
WORKING = [("action", "Action"), ("impact", "Impact"), ("notes", "Notes")]
NOTES = [("sorting", "Sorting"), ("needed", "Still needed")]
EXTRAS = [("report", "Report"), ("notes", "Notes"), ("rules", "Rules"), ("sources", "Sources and downloads")]
# Turns on the page's tools for an AI assistant in Chrome's trial. Public, and tied to the site's address.
# From https://developer.chrome.com/origintrials/
WEBMCP_TOKEN = ""
DOWNLOADS = [
    ("opb-worksheet.xlsx", "Spreadsheet", "Excel 2019 or later"),
    ("index.html", "This page", "One file that works offline in any browser"),
    ("opb-agent-guide.txt", "AI agent guide", "The same rules as plain text, for an AI agent"),
    ("rules.json", "Rules as data", "Every rule, quote, limit and check, for a program"),
]


def words(check):
    """Turn the words of a check into exact text to find."""
    for word in check["words"]:
        if word.startswith("="):
            yield {"find": word[1:], "show": word[1:], "exact": True}
            continue
        stem = word.removesuffix("*")
        find = " ".join(re.sub(f"[{re.escape(workbook.PUNCTUATION)}]", " ", stem).split())
        starts = stem != word
        yield {"find": f" {find}" if starts else f" {find} ", "show": f"{stem}…" if starts else stem, "exact": False}


def load():
    """Read the rules, fill in the optional parts and refuse mistakes."""
    data = tomllib.loads((HERE / "rules.toml").read_text(encoding="utf-8"))
    ids = [block["id"] for block in data["blocks"]]
    for block in data["blocks"]:
        for key, default in {"limit": None, "phrases": [], "qualities": []}.items():
            block.setdefault(key, default)
    for rule in data["rules"]:
        rule.setdefault("blocks", [])
        rule.setdefault("quote", "")
        rule.setdefault("cite", "Advice")
        rule["order"] = GROUPS.index(rule["group"])
        if rule["kind"] == "rule" and not (rule["quote"] and rule["cite"] != "Advice"):
            raise ValueError(f"rule {rule['id']} needs a cite and a quote")
        if unknown := set(rule["blocks"]) - set(ids):
            raise ValueError(f"rule {rule['id']} names unknown blocks {unknown}")
    afi = data["sources"][0]["url"]
    qualities = [quality for block in data["blocks"] for quality in block["qualities"]]
    for item in data["blocks"] + data["rules"] + qualities:
        item["url"] = f"{afi}#page={item['page']}" if item.get("kind") != "advice" else ""
    urls = {rule["id"]: rule["url"] for rule in data["rules"]}
    cites = {rule["id"]: rule["cite"] for rule in data["rules"]}
    if len(cites) != len(data["rules"]):
        raise ValueError("two rules share an id")
    for check in data["checks"]:
        only, skip = check.pop("only", ids), check.pop("except", [])
        blocks = [block for block in only if block not in skip]
        rule = check.get("rule", "")
        check.update(
            words=sorted(words(check), key=lambda word: not word["exact"]), blocks=blocks, allow=check.get("allow", []),
            missing=check.get("missing", False), rule=rule, cite=cites[rule] if rule else "", url=urls[rule] if rule else "",
        )
    return data


def digest(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def colors(theme):
    def variables(mode):
        return " ".join(f"--{name}: {value};" for name, value in theme[mode].items())
    return f":root {{ {variables('light')} }}\n@media screen and (prefers-color-scheme: dark) {{ :root {{ {variables('dark')} }} }}\n"


def page(data, theme, guide_text):
    source = HERE / "src"
    css = colors(theme) + (source / "page.css").read_text(encoding="utf-8")
    js = (source / "page.js").read_text(encoding="utf-8")
    embedded = {
        "title": "OFFICER PERFORMANCE BRIEF DRAFT", "working": WORKING, "notes": NOTES, "checks": data["checks"], "guide": guide_text,
        "blocks": [{"id": b["id"], "name": b["name"], "kind": b["kind"], "limit": b["limit"]} for b in data["blocks"]],
    }
    env = Environment(loader=FileSystemLoader(source), autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    csp = f"default-src 'none'; script-src {digest(js)}; style-src {digest(css)}; img-src data:; base-uri 'none'; require-trusted-types-for 'script'; trusted-types 'none'; form-action 'none'"
    return env.get_template("page.html").render(
        **data, css=Markup(css), js=Markup(js), csp=Markup(csp), extras=EXTRAS, working=WORKING, notes=NOTES, downloads=DOWNLOADS, webmcp_token=WEBMCP_TOKEN,
        data=Markup(json.dumps(embedded, ensure_ascii=False).replace("<", "\\u003c")),
    )


def rules_json(data):
    """The rules for a program, with how to use the checks."""
    method = (
        "Join a block's statements with one space, turn each run of white space into one space, and trim. The length is the number of "
        "characters. Skip an empty block. Then try each check that lists the block. An exact word is found anywhere in the lower-case text. "
        f"Any other word is found in the lower-case text with each of {workbook.PUNCTUATION}\" turned into a space, runs of spaces made one, "
        "a space added at both ends, and every phrase in allow (with a space on each side) replaced by ' | '. A word found breaks the "
        "check. When missing is true, no word found breaks it."
    )
    rules = [{key: rule[key] for key in ("id", "group", "kind", "text", "cite", "url", "quote", "blocks")} for rule in data["rules"]]
    return json.dumps({"about": data["about"], "blocks": data["blocks"], "rules": rules, "how_to_check": method, "checks": data["checks"]}, ensure_ascii=False, indent=1) + "\n"


def llms(data):
    """An index for AI agents that find the site, in the llmstxt.org format."""
    about = data["about"]
    files = {name: (label, note) for name, label, note in DOWNLOADS}
    order = ["opb-agent-guide.txt", "index.html", "opb-worksheet.xlsx", "rules.json"]
    links = {"index.html": ("Web page", "The worksheet, which opens a drafted OPB, counts it and checks it")}
    lines = [f"- [{label}]({about['site']}{'' if name == 'index.html' else name}): {note}" for name in order for label, note in [links.get(name, files[name])]]
    return "\n".join([
        f"# {about['title']}", "",
        f"> Write an Air Force Officer Performance Brief (OPB) against the rules of {about['edition']}. Unofficial.", "",
        "To help someone write an OPB, read the AI agent guide and follow its steps.", "",
        "## Files", "", *lines, "",
    ])


def guide(data, cells):
    def wrap(text, start=""):
        return textwrap.fill(text, 79, initial_indent=start, subsequent_indent=" " * len(start), break_long_words=False, break_on_hyphens=False)

    def line(rule):
        return rule["text"] if rule["kind"] == "advice" else f"{rule['text']} ({rule['cite']})"

    env = Environment(loader=FileSystemLoader(HERE / "src"), undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.filters.update(wrap=wrap, line=line)
    areas = {block["id"] for block in data["blocks"] if block["kind"] == "area"}
    sheets = {}
    for sheet, label, cell in cells:
        sheets.setdefault(sheet, []).append(f"{label} {cell}")
    shared = [rule["id"] for rule in data["rules"] if areas <= set(rule["blocks"])]
    text = env.get_template("guide.txt").render(**data, shared=shared, sheets=sheets)
    # Plain ASCII survives every upload and paste.
    for old, new in {"“": '"', "”": '"', "’": "'", "—": "-", "…": "..."}.items():
        text = text.replace(old, new)
    text.encode("ascii")
    return re.sub(r"\n{4,}", "\n\n\n", text).strip() + "\n"


def main():
    data = load()
    theme = tomllib.loads((HERE / "theme.toml").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    cells = workbook.build(OUT / "opb-worksheet.xlsx", data, theme["light"], WORKING, NOTES)
    guide_text = guide(data, cells)
    (OUT / "opb-agent-guide.txt").write_text(guide_text, encoding="utf-8")
    (OUT / "rules.json").write_text(rules_json(data), encoding="utf-8")
    (OUT / "llms.txt").write_text(llms(data), encoding="utf-8")
    (OUT / "index.html").write_text(page(data, theme, guide_text), encoding="utf-8")
    print(*(f"{path.relative_to(HERE)}  {path.stat().st_size:,} bytes" for path in sorted(OUT.iterdir())), sep="\n")


if __name__ == "__main__":
    main()
