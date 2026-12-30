"""Build the spreadsheet, the web page and the agent skill from skills/write-opb/rules.toml.

    pip install -r requirements.txt
    python build.py          # writes _site/ and skills/write-opb/SKILL.md
"""
import base64
import hashlib
import json
import re
import shutil
import sys
import tomllib
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape

HERE = Path(__file__).parent
OUT = HERE / "_site"
SKILL = HERE / "skills" / "write-opb"
sys.path.insert(0, str(SKILL / "scripts"))
import check_opb  # noqa: E402
import workbook  # noqa: E402

GROUPS = ["Statements", "Duty description", "Stratification", "Mandatory comments", "Recommendations", "Leave out", "Get help"]
WORKING = [("action", "Action"), ("impact", "Impact")]
WRITERS = {"Rater": "Rater", "HLR": "Higher level reviewer"}
EXTRAS = [("report", "Report"), ("rules", "Rules"), ("sources", "Sources and downloads")]
# Turns on the page's tools for an AI assistant in Chrome's trial. Public, and tied to the site's address.
# From https://developer.chrome.com/origintrials/
WEBMCP_TOKEN = ""
DOWNLOADS = [
    ("opb-worksheet.xlsx", "Spreadsheet", "Excel 2019 or later"),
    ("index.html", "This page", "One file that works offline in any browser"),
    ("SKILL.md", "AI agent guide", "Steps and rules for an AI agent. Paste or upload it to any AI chat"),
    ("opb-skill.zip", "Agent skill", "The guide, rules and a checker, to install in Claude or another agent"),
]


def load():
    data = check_opb.load(SKILL / "rules.toml")
    now = datetime.now(UTC)
    data["about"]["built"] = f"{now.day} {now:%B %Y}"
    for rule in data["rules"]:
        rule["order"] = GROUPS.index(rule["group"])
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
        "title": "OFFICER PERFORMANCE BRIEF DRAFT", "working": WORKING, "checks": data["checks"], "unused": data["about"]["unused"], "guide": guide_text,
        "blocks": [{"id": b["id"], "name": b["name"], "kind": b["kind"], "limit": b["limit"], "limitFrom": b["limit_from"], "limitUrl": b["limit_url"]} for b in data["blocks"]],
    }
    env = Environment(loader=FileSystemLoader(source), autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    limits = str(escape(data["about"]["limits"]))
    for source in data["sources"]:
        if "limits" in source:
            limits = limits.replace(source["limits"], Markup('<a href="{}" target="_blank" rel="noopener">{}</a>').format(source["url"], source["limits"]))
    csp = f"default-src 'none'; script-src {digest(js)}; style-src {digest(css)}; img-src data:; base-uri 'none'; require-trusted-types-for 'script'; trusted-types opb; worker-src 'self'; form-action 'none'"
    icon = "data:image/svg+xml;base64," + base64.b64encode(env.get_template("icon.svg").render(theme["light"]).strip().encode()).decode()
    return env.get_template("page.html").render(
        **data, icon=icon, limits=Markup(limits), css=Markup(css), js=Markup(js), csp=Markup(csp), extras=EXTRAS, writers=WRITERS, working=WORKING, downloads=DOWNLOADS, webmcp_token=WEBMCP_TOKEN,
        data=Markup(json.dumps(embedded, ensure_ascii=False).replace("<", "\\u003c")),
    )


def llms(data):
    """An index for AI agents that find the site, in the llmstxt.org format."""
    about = data["about"]
    files = {name: (label, note) for name, label, note in DOWNLOADS}
    order = ["SKILL.md", "index.html", "opb-worksheet.xlsx", "opb-skill.zip"]
    links = {"index.html": ("Web page", "The worksheet, which opens a drafted OPB, counts it and checks it")}
    lines = [f"- [{label}]({about['site']}{'' if name == 'index.html' else name}): {note}" for name in order for label, note in [links.get(name, files[name])]]
    return "\n".join([
        f"# {about['title']}", "",
        f"> Write an Air Force Officer Performance Brief (OPB) against the rules of {about['edition']}. Unofficial.", "",
        "To help someone write an OPB, read the AI agent guide and follow its steps.", "",
        "## Files", "", *lines, "",
    ])


def guide(data, cells):
    def line(rule):
        return rule["text"] if rule["kind"] == "advice" else f"{rule['text']} ({rule['cite']})"

    env = Environment(loader=FileSystemLoader(HERE / "src"), undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.filters["line"] = line
    areas = {block["id"] for block in data["blocks"] if block["kind"] == "area"}
    sheets = {}
    for sheet, label, cell in cells:
        sheets.setdefault(sheet, []).append(f"{label} {cell}")
    shared = [rule["id"] for rule in data["rules"] if areas <= set(rule["blocks"])]
    text = env.get_template("SKILL.md").render(**data, shared=shared, sheets=sheets)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def write_skill(guide_text):
    """The skill is kept in the repository, so an agent can install it from there."""
    (SKILL / "SKILL.md").write_text(guide_text, encoding="utf-8")
    shutil.copy(SKILL / "SKILL.md", OUT)
    with zipfile.ZipFile(OUT / "opb-skill.zip", "w", zipfile.ZIP_DEFLATED) as bundle:
        for name in ("SKILL.md", "rules.toml", "scripts/check_opb.py"):
            bundle.write(SKILL / name, f"{SKILL.name}/{name}")


def main():
    data = load()
    theme = tomllib.loads((HERE / "theme.toml").read_text(encoding="utf-8"))
    OUT.mkdir(exist_ok=True)
    cells = workbook.build(OUT / "opb-worksheet.xlsx", data, theme["light"], WORKING, WRITERS)
    guide_text = guide(data, cells)
    write_skill(guide_text)
    (OUT / "llms.txt").write_text(llms(data), encoding="utf-8")
    (OUT / "index.html").write_text(page(data, theme, guide_text), encoding="utf-8")
    shutil.copy(HERE / "src" / "sw.js", OUT)
    print(*(f"{path.relative_to(HERE)}  {path.stat().st_size:,} bytes" for path in sorted(OUT.iterdir())), sep="\n")


if __name__ == "__main__":
    main()
