"""Count and check a drafted OPB, written in the Output format of SKILL.md.

    python3 scripts/check_opb.py draft.txt

Needs Python 3.11 or later.
"""
import re
import sys
import tomllib
from pathlib import Path

RULES = Path(__file__).parents[1] / "rules.toml"
PUNCTUATION = '.,;:()“”\'’/-–—'


def words(check):
    """Turn the words of a check into exact text to find."""
    for word in check["words"]:
        if word.startswith("="):
            yield {"find": word[1:], "show": word[1:], "exact": True}
            continue
        stem = word.removesuffix("*")
        find = " ".join(re.sub(f"[{re.escape(PUNCTUATION)}]", " ", stem).split())
        starts = stem != word
        yield {"find": f" {find}" if starts else f" {find} ", "show": f"{stem}…" if starts else stem, "exact": False}


def load(path=RULES):
    """Read the rules, fill in the optional parts and refuse mistakes."""
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    ids = [block["id"] for block in data["blocks"]]
    named = {source["limits"]: source["url"] for source in data["sources"] if "limits" in source}
    for block in data["blocks"]:
        for key, default in {"phrases": [], "qualities": []}.items():
            block.setdefault(key, default)
        block["limit_url"] = named[block["limit_from"]]
    for rule in data["rules"]:
        rule.setdefault("blocks", [])
        rule.setdefault("quote", "")
        rule.setdefault("cite", "Advice")
        if rule["kind"] == "rule" and not (rule["quote"] and rule["cite"] != "Advice"):
            raise ValueError(f"rule {rule['id']} needs a cite and a quote")
        if unknown := set(rule["blocks"]) - set(ids):
            raise ValueError(f"rule {rule['id']} names unknown blocks {unknown}")
    afi = data["sources"][0]["url"]
    qualities = [quality for block in data["blocks"] for quality in block["qualities"]]
    for item in data["blocks"] + data["rules"] + qualities:
        item["url"] = f"{afi}#page={item['page']}" if item.get("kind") != "advice" else ""
    for block in data["blocks"]:
        block["examples_url"] = block["url"] if block["examples_from"] == block["cite"] else named[block["examples_from"]]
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


def clean(text):
    return " ".join(text.split())


def problems(data, block, text):
    """The checks this block breaks, each with the word that did it."""
    lower = text.lower()
    words = " " + clean(re.sub(f"[{re.escape(PUNCTUATION)}\"]", " ", lower)) + " "
    for check in data["checks"] if text else []:
        if block not in check["blocks"]:
            continue
        kept = words
        for phrase in check["allow"]:
            kept = kept.replace(f" {phrase} ", " | ")
        hit = next((word["show"] for word in check["words"] if word["find"] in (lower if word["exact"] else kept)), None)
        if check["missing"] and hit is None:
            yield check, ""
        elif hit is not None and not check["missing"]:
            yield check, hit


def read(data, draft):
    """The text under each block's heading."""
    names = {block["name"].upper(): block["id"] for block in data["blocks"]}
    found, current = {}, None
    for line in draft.splitlines():
        title = re.sub(r"\s*\([^)]*\)$", "", line.strip("#*_: ")).strip("*_: ").upper()
        if line[:1].isspace() or not title:
            title = None
        if title in names:
            current = names[title]
            found[current] = []
        elif title in ("NOTES", "SORTING", "STILL NEEDED") or title and ": STATEMENT " in title and title.split(":")[0] in names:
            current = None
        elif current:
            found[current].append(line)
    return {block: clean(" ".join(lines)) for block, lines in found.items()}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data = load()
    texts = read(data, Path(sys.argv[1]).read_text(encoding="utf-8"))
    if not texts:
        sys.exit("No block headings found, such as DUTY DESCRIPTION.")
    for block in data["blocks"]:
        text = texts.get(block["id"], "")
        limit = block["limit"]
        over = f", {len(text) - limit} over the limit ({block['limit_from']})" if len(text) > limit else ""
        print(f"{block['name']}: {len(text)}/{limit} characters{over}")
        for check, word in problems(data, block["id"], text):
            print(f"  - {check['text']}" + (f": {word}" if word else "") + (f" ({check['cite']})" if check["cite"] else ""))


if __name__ == "__main__":
    main()
