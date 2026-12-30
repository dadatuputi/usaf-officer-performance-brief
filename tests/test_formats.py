"""The page and the spreadsheet give the same text, counts and warnings, and the page behaves.

    pip install -r requirements.txt -r requirements-test.txt
    python build.py && python -m pytest tests

Needs LibreOffice (soffice) to calculate the spreadsheet.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import tomllib
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from xml.etree import ElementTree

import openpyxl
import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[1]
SITE = ROOT / "_site"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills" / "write-opb" / "scripts"))
import build  # noqa: E402
import check_opb  # noqa: E402

DATA = build.load()
BLOCKS = {block["id"]: block for block in DATA["blocks"]}
AREAS = [key for key, block in BLOCKS.items() if block["kind"] == "area"]

# Made-up officers. Each draft maps a block to its text, or an area to two statements.
DRAFTS = {
    "clean": {
        "duty": "Leads a 40-person network flight.\nManages $2M in equipment.",
        "rater_strat": "#3/7 Capts, #1/4 Flt/CCs", "hlr_strat": "THIS SECTION NOT USED",
        "mission": ("Capt Snuffy led 12 Airmen to restore the base network in 4 hours, which kept 3 squadrons flying.", "They rebuilt the recovery plan, cutting outages by half."),
        "people": ("", "  Capt Snuffy   mentored 5 lieutenants;\n all qualified early.  "),
        "resources": ("THIS SECTION NOT USED", ""), "unit": ("“Quoted” words – and a dash", "x"),
        "mandatory": "PFA: 91.7; Excellent; Exemptions: None.",
        "hlr": "Send to Intermediate Developmental Education, then Air Staff.",
    },
    "breaks": {
        "duty": "Senior leader; retirement pending. Earned an MBA, pregnant wife",
        "rater_strat": "Top 5%/50 CGOs of the Quarter", "hlr_strat": "#1/50 as Sq CGO of the Quarter, #2/9 Flight/CCs",
        "mission": ("My #1 captain, promote now!!", "PFA 95; [NEED: result]"),
        "people": ("Hurt in surgery, injured twice", "Finished ACSC and a master’s degree."),
        "resources": ("a" * 200, "b" * 150), "unit": ("a" * 175, "b" * 174),
        "mandatory": "Ratee met all command climate requirements.",
        "hlr": "Senior Developmental Education, then senior leader. Received the medal." + "z" * 250,
    },
    "lookalikes": {
        "duty": "Guided the insider sosial aide; compromoted? Bonusless topic, medalist",
        "mission": ("Seniority rules and SOS-trained", "(ACSC)"),
        "people": ("Senior Airman Doe and senior-airman roles", ""),
        "mandatory": "pfa: Not Required", "rater_strat": "topmost",
    },
    "empty": {},
}


def expected(draft):
    """The finished text, worked out here and not by either format."""
    return {key: " ".join(" ".join(draft.get(key, "") if isinstance(draft.get(key, ""), tuple) else (draft.get(key, ""),)).split()) for key in BLOCKS}


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as play:
        path = "/opt/pw-browsers/chromium"
        chrome = play.chromium.launch(executable_path=path if os.path.exists(path) else None, args=["--enable-features=WebMCP"])
        yield chrome
        chrome.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(accept_downloads=True, viewport={"width": 1400, "height": 900})
    page = context.new_page()
    page.problems = []
    page.on("console", lambda message: message.type in ("error", "warning") and page.problems.append(message.text))
    page.on("pageerror", lambda error: page.problems.append(str(error)))
    page.on("request", lambda request: request.url.startswith("http") and page.problems.append(request.url))
    page.goto((SITE / "index.html").as_uri())
    yield page
    assert page.problems == []
    context.close()


def fill(page, draft):
    for key, value in draft.items():
        fields = {f"{key}-1": value[0], f"{key}-2": value[1]} if key in AREAS else {f"{key}-text": value}
        for field, text in fields.items():
            page.evaluate("([id, text]) => { const box = document.getElementById(id); box.value = text; box.dispatchEvent(new Event('input', { bubbles: true })); }", [field, text])


def page_result(page):
    return page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#report article')].map((node) => [
        node.querySelector('[data-final]').dataset.final,
        { text: node.querySelector('.final').textContent, count: String(report().blocks.find((block) => block.block === node.querySelector('[data-final]').dataset.final).length),
          warnings: [...node.querySelectorAll('.warnings li')].map((item) => [...item.childNodes].map((part) => part.className === 'cite' ? `(${part.textContent})` : part.textContent).join('')) }]))""")


@pytest.fixture(scope="session")
def sheets(tmp_path_factory):
    """Every draft typed into a copy of the workbook and calculated by LibreOffice."""
    folder = tmp_path_factory.mktemp("sheets")
    for name, draft in DRAFTS.items():
        book = openpyxl.load_workbook(SITE / "opb-worksheet.xlsx")
        for key, value in draft.items():
            sheet = book[BLOCKS[key]["name"]]
            cells = guide_cells()[BLOCKS[key]["name"]]
            for cell, text in zip((cells["Statement 1"], cells["Statement 2"]) if key in AREAS else (cells["Text"],), value if key in AREAS else (value,)):
                sheet[cell] = "'" + text if text.startswith("=") else text or None
        book.save(folder / f"{name}.xlsx")
    out = folder / "out"
    subprocess.run([shutil.which("soffice"), "--headless", "--convert-to", "xlsx", "--outdir", out, *folder.glob("*.xlsx")], check=True, capture_output=True, timeout=240)
    return {name: openpyxl.load_workbook(out / f"{name}.xlsx", data_only=True) for name in DRAFTS}


def guide_cells():
    """The cells the agent guide tells an agent to fill in."""
    text = (SITE / "SKILL.md").read_text(encoding="utf-8")
    cells = {}
    for line in text.split("## Fill in opb-worksheet.xlsx")[1].splitlines():
        sheet, _, rest = line.removeprefix("- ").partition(": ")
        if sheet in {block["name"] for block in BLOCKS.values()}:
            cells[sheet] = dict(part.rsplit(" ", 1) for part in rest.split(", "))
    return cells


def sheet_result(book):
    rows = list(book["Calc"].iter_rows(min_row=2, max_row=1 + len(BLOCKS), max_col=5, values_only=True))
    return {key: {"text": row[1] or "", "count": str(row[3]), "warnings": [line for line in (row[4] or "").split("\n") if line]} for key, row in zip(BLOCKS, rows)}


@pytest.mark.parametrize("name", DRAFTS)
def test_both_formats_agree(name, page, sheets):
    fill(page, DRAFTS[name])
    from_page, from_sheet = page_result(page), sheet_result(sheets[name])
    assert {key: value["text"] for key, value in from_page.items()} == expected(DRAFTS[name])
    assert from_page == from_sheet


def test_warnings_find_what_they_should(page):
    fill(page, DRAFTS["breaks"])
    found = {key: " | ".join(value["warnings"]) for key, value in page_result(page).items()}
    for key, words in {
        "duty": ["senior", "retirement", "mba", "pregnan…", "wife"], "rater_strat": ["%", "cgo…", "of the quarter"],
        "mission": ["#", "promot…", "!!", "pfa", "need"], "people": ["surgery", "master's"],
        "resources": ["1 over the limit (2023 OPB overview)"], "hlr_strat": ["2 over the limit (AF Form 715)"], "mandatory": ["No fitness comment"], "hlr": ["senior", "medal", "over the limit"],
    }.items():
        for word in words:
            assert word in found[key], key
    assert found["unit"] == ""


def test_no_false_alarms(page):
    fill(page, DRAFTS["clean"])
    assert all(value["warnings"] == [] for value in page_result(page).values())
    page.evaluate("document.querySelectorAll('textarea').forEach((box) => { box.value = ''; })")
    fill(page, DRAFTS["lookalikes"])
    assert {key for key, value in page_result(page).items() if value["warnings"]} == {"mission"}


def test_no_formula_errors(sheets):
    for book in sheets.values():
        for sheet in book:
            for row in sheet.iter_rows(values_only=True):
                assert not [cell for cell in row if isinstance(cell, str) and re.match(r"#(NAME|VALUE|REF|N/A|DIV)", cell)], sheet.title


def test_order_checkbox(tmp_path):
    book = openpyxl.load_workbook(SITE / "opb-worksheet.xlsx")
    sheet = book["Executing the Mission"]
    cells = guide_cells()["Executing the Mission"]
    sheet[cells["Statement 1"]], sheet[cells["Statement 2"]], sheet[cells["Statement 1 first"]] = "One.", "Two.", False
    book.save(tmp_path / "order.xlsx")
    subprocess.run([shutil.which("soffice"), "--headless", "--convert-to", "xlsx", "--outdir", tmp_path / "out", tmp_path / "order.xlsx"], check=True, capture_output=True, timeout=120)
    assert sheet_result(openpyxl.load_workbook(tmp_path / "out" / "order.xlsx", data_only=True))["mission"]["text"] == "Two. One."


def test_save_and_open_round_trip(page):
    draft = DRAFTS["clean"] | {"duty": "Leads a flight.\nLEADING PEOPLE\nand more"}
    fill(page, draft)
    page.evaluate("document.getElementById('mission-1-action').value = 'Led\\nthem'; document.querySelector('[name=mission-1-qualities]').click()")
    page.locator("#notes").evaluate("(box) => { box.value = 'Ask about results'; }")
    before = page.evaluate("read()")
    with page.expect_download() as download:
        page.click("#save")
    text = Path(download.value.path()).read_text()
    page.click("#clear")
    assert not any(page.evaluate("read()"))
    page.click("#open")
    page.fill("#draft", text)
    page.click("#open-draft")
    after = page.evaluate("read()")
    squeeze = lambda values: [" ".join(v.split()) if isinstance(v, str) else v for v in values]
    # An empty first statement closes up.
    people = [i for i, box in enumerate(page.evaluate("inputs.map((input) => input.id)")) if box in ("people-1", "people-2")]
    before[people[0]], before[people[1]] = before[people[1]], ""
    assert squeeze(after) == squeeze(before)


def test_open_an_agents_answer(page):
    fill(page, {"duty": "Keep me"})
    page.evaluate("document.getElementById('notes').value = 'Mine'")
    page.click("#open")
    page.fill("#draft", "nothing here")
    page.click("#open-draft")
    assert "No block headings" in page.text_content("#open-error")
    page.fill("#draft", "Here is your draft:\n\n**EXECUTING THE MISSION (limit 350)**\nFirst one.\n\nSecond one.\n\n---\n\n## Leading people:\nThird.\n\nSTILL NEEDED\n- result")
    page.click("#open-draft")
    assert page.text_content("#toast span") == "2 blocks opened"
    result = page_result(page)
    assert (result["mission"]["text"], result["people"]["text"], result["duty"]["text"]) == ("First one. Second one.", "Third.", "Keep me")
    assert page.input_value("#notes") == "Mine\n\nHere is your draft:\n\nSTILL NEEDED\n- result"
    page.click("#toast button")
    assert page_result(page)["mission"]["text"] == ""
    assert page_result(page)["duty"]["text"] == "Keep me"


def test_wording_swap_and_copy(page):
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.click("nav a[href='#mandatory']")
    page.click("text=PFA: Not Required")
    page.click("text=Ratee met all command climate requirements.")
    page.click("#mandatory [data-copy]")
    assert page.evaluate("navigator.clipboard.readText()") == "PFA: Not Required Ratee met all command climate requirements."
    page.click("nav a[href='#mission']")
    page.fill("#mission-1", "One.")
    page.fill("#mission-2", "Two.")
    page.click("#mission [data-swap]")
    assert page_result(page)["mission"]["text"] == "Two. One."


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", [1400, 768, 390, 300])
def test_layout(browser, width, scheme):
    context = browser.new_context(viewport={"width": width, "height": 900}, color_scheme=scheme)
    page = context.new_page()
    page.goto((SITE / "index.html").as_uri())
    fill(page, DRAFTS["breaks"])
    for view in page.evaluate("[...document.querySelectorAll('.view')].map((node) => node.id)"):
        page.evaluate("(id) => { location.hash = id; }", view)
        page.wait_for_selector(f"#{view}.current")
        problems = page.evaluate("""() => {
          const seen = (node) => node.getClientRects().length > 0;
          const bad = [];
          if (document.documentElement.scrollWidth > innerWidth) bad.push('page scrolls sideways');
          for (const node of document.querySelectorAll('button, select, summary, nav a, .links a, .qualities label')) {
            const box = node.getBoundingClientRect();
            if (seen(node) && (box.height < 43.5 || box.width < 43.5)) bad.push(`small: ${node.textContent.trim()} ${box.width}x${box.height}`);
          }
          for (const node of document.querySelectorAll('main *, header *, nav *')) {
            if (seen(node) && node.scrollWidth > node.clientWidth + 1 && node.clientWidth && getComputedStyle(node).display !== 'inline') bad.push(`clipped: ${node.tagName} ${node.textContent.trim().slice(0, 40)}`);
          }
          return bad;
        }""")
        assert problems == [], view
        if shots := os.environ.get("SHOTS"):
            page.screenshot(path=f"{shots}/{view}-{width}-{scheme}.png", full_page=True)
    context.close()


def test_llms_txt_links_to_built_files():
    text = (SITE / "llms.txt").read_text(encoding="utf-8")
    site = DATA["about"]["site"]
    links = re.findall(r"^- \[[^]]+\]\(([^)]+)\): .+$", text, re.M)
    assert text.startswith(f"# {DATA['about']['title']}\n")
    assert len(links) == 4
    for link in links:
        assert link.startswith(site)
        assert (SITE / (link[len(site):] or "index.html")).is_file()
    assert f'rel="describedby" href="{site}llms.txt"' in (SITE / "index.html").read_text(encoding="utf-8")


def test_the_skill_checks_like_the_page(page):
    """The skill's script finds what the page finds."""
    for name, draft in DRAFTS.items():
        page.reload()
        fill(page, draft)
        shown = page.evaluate("report()")["blocks"]
        for block, text in zip(shown, expected(draft).values()):
            found = [check["text"] for check, _ in check_opb.problems(DATA, block["block"], text)]
            assert (block["text"], block["length"], [warning["problem"] for warning in block["warnings"]]) == (text, len(text), found), (name, block["name"])


def test_copy_for_an_agent(page):
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    fill(page, {"duty": "Leads 40 Airmen."})
    page.click("nav a[href='#report']")
    page.click("[data-copy='agent']")
    text = page.evaluate("navigator.clipboard.readText()")
    assert text.startswith((SITE / "SKILL.md").read_text(encoding="utf-8").strip())
    assert text.split("THE USER'S DRAFT SO FAR")[1].strip().startswith("OFFICER PERFORMANCE BRIEF DRAFT\n\nDUTY DESCRIPTION (limit 450)\nLeads 40 Airmen.")


def test_an_assistant_can_use_the_page(browser):
    """WebMCP needs a secure address and the flag set in browser()."""
    page = browser.new_page()
    page.route("https://opb.test/", lambda route: route.fulfill(path=SITE / "index.html", content_type="text/html"))
    page.goto("https://opb.test/")

    def call(name, values):
        return page.evaluate("""async ([name, values]) => {
            const tool = (await document.modelContext.getTools()).find((item) => item.name === name);
            const answer = await document.modelContext.executeTool(tool, values);
            return typeof answer === 'string' ? JSON.parse(answer) : answer; }""", [name, values])

    assert call("get_opb_guide", {})["guide"] == (SITE / "SKILL.md").read_text(encoding="utf-8")
    fill(page, {"duty": "Keep me", "people": ("Old", "Older")})
    answer = call("write_opb_blocks", {"blocks": [{"block": "mission", "text": "My #1 captain.\nSecond."}, {"block": "people", "text": "Third."}]})
    assert answer == call("check_opb", {})
    blocks = {block["block"]: block for block in answer["blocks"]}
    assert [blocks[key]["text"] for key in ("duty", "mission", "people")] == ["Keep me", "My #1 captain. Second.", "Third."]
    assert blocks["mission"]["warnings"] == [{"problem": "Ranking outside a stratification block", "word": "#", "cite": "Para 3.15.4", "url": next(rule["url"] for rule in DATA["rules"] if rule["id"] == "strat-place")}]
    assert page.text_content("#toast span") == "2 blocks written"
    page.click("#toast button")
    assert page_result(page)["people"]["text"] == "Old Older"
    for bad in ({"blocks": [{"block": "wrong", "text": "x"}]}, {"blocks": []}, {"blocks": [{"block": "duty", "text": "x"}, {"block": "hlr", "text": 5}]}):
        try:
            assert "Nothing written" in call("write_opb_blocks", bad)["error"]
        except PlaywrightError:
            pass  # the browser may refuse the input itself
    assert page_result(page)["duty"]["text"] == "Keep me"
    page.close()


def test_injected_script_is_refused(page):
    assert page.evaluate("() => { try { document.body.innerHTML = '<b>x</b>'; return 'ran'; } catch (error) { return error.name; } }") == "TypeError"
    page.problems.clear()


def test_citations_open_the_afi(page):
    afi = DATA["sources"][0]["url"]
    others = {source["limits"]: source["url"] for source in DATA["sources"] if "limits" in source}
    links = page.eval_on_selector_all("a.cite:not(details a)", "all => all.map((link) => [link.textContent, link.href, link.target])")
    assert len(links) > len([rule for rule in DATA["rules"] if rule["kind"] == "rule"])
    for text, url, target in links:
        assert url == others[text] if text in others else re.fullmatch(re.escape(afi) + r"#page=\d+", url), text
        assert target == "_blank"
    book = openpyxl.load_workbook(SITE / "opb-worksheet.xlsx")
    cited = [row[6] for row in book["Rules"].iter_rows(min_row=3) if re.match("Para|Table", str(row[6].value))]
    assert len(cited) == len([rule for rule in DATA["rules"] if rule["kind"] == "rule"])
    for cell in cited:
        assert cell.hyperlink.target == afi
        assert re.fullmatch(r"page=\d+", cell.hyperlink.location)


def test_a_warning_links_to_its_rule_and_the_afi(page):
    fill(page, {"mission": ("My #1 captain.", "")})
    links = page.eval_on_selector_all("#mission .warnings a", "all => all.map((link) => link.getAttribute('href'))")
    rule = next(rule for rule in DATA["rules"] if rule["id"] == "strat-place")
    assert links == ["#rule-strat-place", rule["url"]]
    fill(page, {"rater_strat": "#" * 46})
    assert page.get_attribute("#rater_strat .warnings a.cite", "href").endswith("/af715.pdf")


def test_guide_and_rules_match():
    text = " ".join((SITE / "SKILL.md").read_text(encoding="utf-8").split())
    for rule in DATA["rules"]:
        assert " ".join(rule["text"].split()) in text, rule["id"]
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert html.count('<li id="rule-') == len(DATA["rules"])


def test_examples_fit_their_limits():
    for block in DATA["blocks"]:
        for example in block["examples"]:
            assert len(example) <= block["limit"], block["id"]


def test_the_skill_checks_a_draft(tmp_path):
    draft = tmp_path / "draft.txt"
    draft.write_text("SORTING\n- a: b\n\n## Executing the Mission (limit 350)\nMy #1 captain.\n\nSecond.\n\nSTILL NEEDED\nnothing", encoding="utf-8")
    script = ROOT / "skills" / "write-opb" / "scripts" / "check_opb.py"
    out = subprocess.run([sys.executable, script, draft], check=True, capture_output=True, text=True).stdout
    assert "Executing the Mission: 22/350 characters\n  - Ranking outside a stratification block: # (Para 3.15.4)\n" in out


def test_a_verb_goes_in_at_the_cursor(page):
    page.click("nav a[href='#mission']")
    for summary in page.query_selector_all("#mission .working summary"):
        summary.click()
    page.click("[data-verb='led']")
    assert "Place the cursor" in page.text_content("#toast span")
    for start, cursor, result in (("", 0, "Led "), ("Capt Snuffy", 11, "Capt Snuffy led "), ("Capt Snuffy 12 Airmen.", 12, "Capt Snuffy led 12 Airmen."), ("One.", 4, "One. Led ")):
        for box in ("#mission-1", "#mission-2-action", "#mission-1-impact"):
            page.fill(box, start)
            page.evaluate("([box, at]) => document.querySelector(box).setSelectionRange(at, at)", [box, cursor])
            page.click("[data-verb='led']")
            assert page.input_value(box) == result
            assert page.evaluate("(box) => document.activeElement === document.querySelector(box)", box)
    page.keyboard.press("Control+z")
    assert page.input_value("#mission-1-impact") == "One."


def test_no_verb_breaks_a_rule():
    for block in DATA["blocks"]:
        for quality in block["qualities"]:
            for verb in quality["verbs"]:
                assert not list(check_opb.problems(DATA, block["id"], f"Capt Snuffy {verb} it.")), verb


def test_notes_stay_open_from_page_to_page(page):
    page.click(".bar [popovertarget]")
    page.keyboard.type("Ask about May")
    page.click("nav a[href='#people']")
    assert page.is_visible("#notes")
    page.click("#notes-panel button")
    assert not page.is_visible("#notes")
    assert "NOTES\nAsk about May" in page.evaluate("draft()")


def test_opens_without_a_connection(browser):
    """The online copy, served as GitHub Pages serves it."""
    server = ThreadingHTTPServer(("localhost", 0), partial(SimpleHTTPRequestHandler, directory=SITE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context()
    page = context.new_page()
    page.goto(f"http://localhost:{server.server_port}/")
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    server.shutdown()
    server.server_close()
    page.reload()
    assert page.text_content("h1") == "OPB worksheet"
    context.close()


def test_the_section_list_is_on_every_sheet(sheets):
    formulas = openpyxl.load_workbook(SITE / "opb-worksheet.xlsx")
    names = [*(block["name"] for block in BLOCKS.values()), "Report", "Notes", "Rules", "Sources"]
    assert [sheet.title for sheet in formulas if sheet.sheet_state == "visible"] == names
    for name in names:
        links = [cell.value for (cell,) in formulas[name].iter_rows(min_col=2, max_col=2) if cell.hyperlink]
        assert links == [*names, "Source code on GitHub"]
        assert formulas[name].freeze_panes == "E2"
        shown = {row[0]: row[1] for row in sheets["breaks"][name].iter_rows(min_col=2, max_col=3, values_only=True)}
        assert (shown["Improving the Unit"], shown["Managing Resources"]) == ("350/350", "1 warning")
        shown = {row[0]: row[1] for row in sheets["clean"][name].iter_rows(min_col=2, max_col=3, values_only=True)}
        assert [shown[block] for block in ("Managing Resources", "Rater stratification", "HLR stratification")] == ["Not used", "24/45", "Not used"]


def test_the_section_list_counts_and_warns(page):
    fill(page, DRAFTS["breaks"])
    shown = page.eval_on_selector_all("nav a:has(.count)", "all => Object.fromEntries(all.map((link) => [link.firstElementChild.textContent, [link.querySelector('.count').textContent, link.querySelector('.meter')?.style.getPropertyValue('--full')]]))")
    assert shown["Improving the Unit"] == ["350/350", "100%"]
    assert shown["Managing Resources"][0] == "1 warning"
    for text in ("THIS SECTION NOT USED", "The rater is also the HLR", "Rater is also the HLR"):
        fill(page, {"hlr": text, "rater_strat": text})
        assert page.text_content("nav [data-total='hlr']") == page.text_content("nav [data-total='rater_strat']") == "Not used"
        assert not page.is_visible("[data-meter='hlr']")
    fill(page, {"hlr": "", "rater_strat": "#3/7 Capts"})
    assert page.is_visible("[data-meter='hlr']")
    assert (page.text_content("nav [data-total='hlr']"), page.text_content("nav [data-total='rater_strat']")) == ("0/250", "10/45")
    page.click("nav a[href='#mission']")
    page.click("#mission .working summary >> nth=0")
    page.fill("#mission-1-action", "Led them")
    assert page.text_content("[data-working='mission-1']") == "1 filled"


def contrast(first, second):
    def light(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(weight * (part / 12.92 if part <= .04045 else ((part + .055) / 1.055) ** 2.4) for weight, part in zip((.2126, .7152, .0722), parts))
    high, low = sorted((light(first), light(second)), reverse=True)
    return (high + .05) / (low + .05)


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_colors_are_readable(mode):
    theme = tomllib.loads((ROOT / "theme.toml").read_text(encoding="utf-8"))[mode]
    for text in ("ink", "muted", "accent", "bad"):
        for ground in ("page", "soft"):
            assert contrast(theme[text], theme[ground]) >= 4.5, (text, ground)
    assert contrast(theme["on_accent"], theme["accent"]) >= 4.5
    assert contrast(theme["edge"], theme["page"]) >= 3


def test_every_sheet_shows_the_result(sheets):
    """The counts, warnings and text on the sheets a person reads are the calculated ones."""
    places = guide_cells()
    for name, book in sheets.items():
        result = sheet_result(book)
        report = [[cell for cell in row if cell is not None] for row in book["Report"].iter_rows(min_col=6, values_only=True)]
        report = [row for row in report if row]
        for key, block in BLOCKS.items():
            text, warnings = result[key]["text"], "   •   ".join(result[key]["warnings"])
            sheet, limit = book[block["name"]], block["limit"]
            unused = text.upper() in DATA["about"]["unused"]
            length = "Not used" if unused else f"{len(text)}/{limit}"
            assert sheet["H3"].value == length, (name, key)
            assert [block["name"], length] in report, (name, key)
            for shown in filter(None, (text, warnings)):
                assert [shown] in report, (name, key)
            assert not warnings or warnings in [cell for row in sheet.iter_rows(values_only=True) for cell in row], (name, key)
            if key in AREAS:
                for n, statement in enumerate(DRAFTS[name].get(key, ("", "")), 1):
                    cell = sheet[places[block["name"]][f"Statement {n}"]]
                    assert sheet.cell(cell.row - 2, 9).value == len(" ".join(statement.split())), (name, key, n)
            for each in book.worksheets[:-1]:
                row = next(cell.row for (cell,) in each.iter_rows(min_col=2, max_col=2) if cell.value == block["name"])
                assert each.cell(row + 1, 2).value == (0 if unused else len(text)), (name, key, each.title)


def test_the_page_and_every_sheet_name_the_source_and_build_date(page):
    about = DATA["about"]
    built = re.search(r"Built \d{1,2} [A-Z][a-z]+ \d{4}", page.text_content(".origin")).group()
    for view in page.evaluate("[...document.querySelectorAll('.view')].map((node) => node.id)"):
        page.evaluate("(id) => { location.hash = id; }", view)
        page.wait_for_selector(f"#{view}.current")
        assert page.locator(".origin").is_visible()
        assert f"{built}." in page.inner_text(".origin")
        assert page.get_attribute(".origin a", "href") == about["repository"]
    for sheet in openpyxl.load_workbook(SITE / "opb-worksheet.xlsx").worksheets[:-1]:
        cells = [cell for (cell,) in sheet.iter_rows(min_col=2, max_col=2)]
        assert built in [cell.value for cell in cells], sheet.title
        assert about["repository"] in [cell.hyperlink.target for cell in cells if cell.hyperlink], sheet.title


def test_every_citation_is_a_link(page):
    plain = page.evaluate("""() => [...document.querySelectorAll('.cite')]
      .filter((node) => !node.closest('a') && !node.querySelector('a')).map((node) => node.textContent.trim())""")
    assert [text for text in plain if text != "Advice" and not text.endswith(" characters")] == []
    for block in BLOCKS.values():
        assert page.get_attribute(f"#{block['id']} .head a.cite >> text={block['examples_from']}", "href") == block["examples_url"]
    assert page.locator("#rules p a", has_text="AF Form 715").count() and page.locator("#rules p a", has_text="2023 OPB overview").count()
    names = {source["limits"] for source in DATA["sources"] if "limits" in source}
    for sheet in openpyxl.load_workbook(SITE / "opb-worksheet.xlsx").worksheets[:-1]:
        cites = [cell for row in sheet.iter_rows() for cell in row if isinstance(cell.value, str) and (re.match(r"(Table|Para) \d", cell.value) or cell.value in names)]
        assert [cell.coordinate for cell in cites if not cell.hyperlink] == [], sheet.title


def test_the_icon_draws(page):
    size = page.evaluate("""async () => {
      const icon = new Image();
      icon.src = document.querySelector('link[rel=icon]').href;
      await icon.decode();
      return icon.width;
    }""")
    assert size > 0


def test_meters_links_and_lists():
    """Read from the file itself, since openpyxl drops the solid Excel meters when it saves."""
    book = openpyxl.load_workbook(SITE / "opb-worksheet.xlsx")
    limits = [block["limit"] for block in BLOCKS.values()]
    with zipfile.ZipFile(SITE / "opb-worksheet.xlsx") as file:
        raw = [file.read(f"xl/worksheets/sheet{n}.xml").decode() for n in range(1, len(book.sheetnames) + 1)]
    for sheet, xml in zip(book.worksheets[:-1], raw):
        bars = [rule.dataBar for area in sheet.conditional_formatting for rule in area.rules if rule.type == "dataBar"]
        assert [[float(end.val) for end in bar.cfvo] for bar in bars] == [[0, limit] for limit in limits], sheet.title
        assert xml.count("<x14:dataBar ") == len(limits), sheet.title
        for row in sheet.iter_rows():
            for cell in row:
                if not cell.hyperlink:
                    continue
                if cell.hyperlink.location and not cell.hyperlink.target:
                    target, _, place = cell.hyperlink.location.rpartition("!")
                    assert target.strip("'") in book.sheetnames and book[target.strip("'")][place], cell.coordinate
                else:
                    assert cell.hyperlink.target.startswith("https://"), cell.coordinate
    for block in BLOCKS.values():
        lists = book[block["name"]].data_validations.dataValidation
        if block["kind"] == "stratification":
            assert [item.formula1 for item in lists] == [f'"{",".join(block["phrases"])}"']
            assert str(lists[0].sqref).split(":")[0] == guide_cells()[block["name"]]["Text"]


def test_excel_accepts_the_formulas():
    """Limits that Excel enforces and LibreOffice doesn't."""
    old = {"CHAR", "FIND", "IF", "IFERROR", "INDEX", "ISNUMBER", "LEN", "LOWER", "MATCH", "OR", "SUBSTITUTE", "TRIM", "UPPER"}
    with zipfile.ZipFile(SITE / "opb-worksheet.xlsx") as file:
        assert 'fullCalcOnLoad="1"' in file.read("xl/workbook.xml").decode()
        for name in file.namelist():
            if not name.startswith("xl/worksheets/sheet"):
                continue
            for formula in ElementTree.fromstring(file.read(name)).iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}f"):
                strings = re.findall(r'"((?:[^"]|"")*)"', formula.text)
                code = re.sub(r'"(?:[^"]|"")*"', "", formula.text)
                deep = depth = 0
                for mark in code:
                    depth += (mark == "(") - (mark == ")")
                    deep = max(deep, depth)
                assert len(formula.text) <= 8192 and deep <= 64 and depth == 0, (name, formula.text)
                assert all(len(text) <= 255 for text in strings), (name, formula.text)
                # Excel shows #NAME? for a newer function without its prefix.
                assert set(re.findall(r"([\w.]+)\(", code)) <= old | {"_xlfn.TEXTJOIN"}, (name, formula.text)
