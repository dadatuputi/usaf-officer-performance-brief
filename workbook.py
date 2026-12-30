"""Write opb-worksheet.xlsx: one sheet for each block, then the same views as the web page.

The Calc sheet is hidden. It holds the finished text of each block and the
formulas that count and check it the way src/page.js does.
"""
from math import ceil

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name, xl_rowcol_to_cell

from check_opb import PUNCTUATION

SPACES = ["CHAR(9)", "CHAR(10)", "CHAR(13)"]
TALL, THIN = 20, 5  # points; a unit is one row of each
# Columns: the section list, then the content, then the rules beside it.
STRIP, NAME, COUNT, EDGE, LEFT, MARK, RIGHT, MARK2, SIDE, SIDE2 = 0, 1, 2, 3, 5, 6, 7, 8, 10, 11
LIST = {STRIP: 0.6, NAME: 27, COUNT: 11, EDGE: 1, 4: 2}


def swap(text, old, new='" "'):
    for item in old:
        text = f"SUBSTITUTE({text},{item},{new})"
    return text


def quoted(text):
    return '"' + text.replace('"', '""') + '"'


def units(text, width):
    """Units that hold wrapped text in a column about `width` characters wide."""
    lines = sum(max(1, ceil(len(line) / width)) for line in text.split("\n"))
    return ceil((15.5 * lines + 4 + THIN) / (TALL + THIN))


def tall(unit):
    """The tall row of a unit. Row 1 is the bar, and row 2 a gap."""
    return 2 + 2 * unit


class Workbook:
    def __init__(self, path, data, theme, working, writers):
        self.data, self.theme, self.working, self.writers = data, theme, working, writers
        self.book = xlsxwriter.Workbook(path, {"use_future_functions": True, "strings_to_urls": False})
        self.book.set_properties({"title": data["about"]["title"], "comments": data["about"]["edition"]})
        self.cells = []     # what an agent may fill in: sheet, label, cell
        self.finals = {}    # block id: formula for its finished text
        self.styles = {}
        self.sheets = {block["id"]: self.sheet(block["name"], {LEFT: 32, MARK: 6, RIGHT: 32, MARK2: 6, 9: 3, SIDE: 40, SIDE2: 17}) for block in data["blocks"]}
        self.report = self.sheet("Report", {LEFT: 84, MARK: 14})
        self.notes_sheet = self.sheet("Notes", {LEFT: 98})
        self.rules = self.sheet("Rules", {LEFT: 50, MARK: 24, RIGHT: 66})
        self.sources = self.sheet("Sources", {LEFT: 44, MARK: 54, RIGHT: 56})
        self.calc = self.book.add_worksheet("Calc")
        self.calc.hide()

    def style(self, **options):
        key = tuple(sorted(options.items()))
        if key not in self.styles:
            base = {"font_name": "Calibri", "font_size": 12, "font_color": "ink", "valign": "top", "text_wrap": True}
            options = {name: self.theme.get(value, value) if "color" in name else value for name, value in (base | options).items()}
            self.styles[key] = self.book.add_format(options)
        return self.styles[key]

    def ruled(self, **options):
        """A row of a list, under a thin line."""
        return self.style(top=1, top_color="line", **options)

    def sheet(self, name, widths):
        sheet = self.book.add_worksheet(name)
        sheet.hide_gridlines(2)
        for column, width in (LIST | widths).items():
            sheet.set_column(column, column, width, self.style())
        sheet.set_tab_color(self.theme["accent"])
        sheet.freeze_panes(1, EDGE + 1)
        sheet.set_landscape()
        sheet.fit_to_pages(1, 0)
        sheet.last = max(widths)
        return sheet

    def merged(self, sheet, unit, first, last, count, text, style, url=""):
        """One cell over whole units. Returns the unit after it."""
        top, bottom = tall(unit), tall(unit + count - 1)
        if (top, first) != (bottom, last):
            sheet.merge_range(top, first, bottom, last, "", style)
        if url:
            sheet.write_url(top, first, url, style, text)
        elif text.startswith("="):
            sheet.write_formula(top, first, text, style, "")
        else:
            sheet.write_string(top, first, text, style)
        return unit + count

    def head(self, sheet, unit, column, text):
        sheet.write_string(tall(unit), column, text, self.style(bold=True, font_size=13, text_wrap=False))
        return unit + 1

    def title(self, sheet, text, last):
        self.merged(sheet, 0, LEFT, last, 2, text, self.style(bold=True, font_size=20, valign="vcenter"))
        return 2

    def cite(self, sheet, unit, column, rule, count):
        """The citation, linked to its page of the AFI."""
        if rule["url"]:
            self.merged(sheet, unit, column, column, count, rule["cite"], self.ruled(font_color="accent", underline=1), rule["url"])
        else:
            self.merged(sheet, unit, column, column, count, "Advice", self.ruled(font_color="muted"))

    def frame(self, sheet, used):
        """The bar and the section list, the same on every sheet, with each block's count and meter."""
        current = sheet.get_name()
        line = {"bottom": 1, "bottom_color": "line"}
        sheet.set_row(0, 32, self.style(**line))
        sheet.write_string(0, NAME, "OPB worksheet", self.style(bold=True, font_size=14, valign="vcenter", text_wrap=False, **line))
        sheet.set_row(1, 10)
        unit = 0
        for author, title in self.writers.items():
            unit = self.group(sheet, unit, title)
            for block in self.data["blocks"]:
                if block["author"] == author:
                    unit = self.entry(sheet, unit, block["name"], current, block)
        unit = self.group(sheet, unit, "Finish")
        for name in ("Report", "Notes", "Rules", "Sources"):
            unit = self.entry(sheet, unit, name, current)
        small = {"font_size": 11, "valign": "vcenter", "text_wrap": False}
        sheet.write_string(tall(unit + 1), NAME, f"Built {self.data['about']['built']}", self.style(font_color="muted", **small))
        sheet.write_url(tall(unit + 2), NAME, self.data["about"]["repository"], self.style(font_color="accent", underline=1, **small), "Source code on GitHub")
        unit += 3
        used = max(unit, used)
        for i in range(used):
            sheet.set_row(tall(i), TALL)
            sheet.set_row(tall(i) + 1, THIN)
        edge = self.style(right=1, right_color="line")
        for row in range(1, tall(used)):
            sheet.write_blank(row, EDGE, None, edge)
        sheet.print_area(0, LEFT, tall(used), sheet.last)

    def group(self, sheet, unit, title):
        sheet.write_string(tall(unit), NAME, title, self.style(font_color="muted", font_size=11, valign="bottom", text_wrap=False))
        return unit + 1

    def entry(self, sheet, unit, name, current, block=None):
        row, here = tall(unit), {"bg_color": "soft", "bold": True} if name == current else {}
        if here:
            sheet.write_blank(row, STRIP, None, self.style(bg_color="accent"))
        sheet.write_url(row, NAME, f"internal:'{name}'!{self.starts.get(name, 'F3')}", self.style(valign="vcenter", text_wrap=False, **here), name, f"Go to {name}")
        right = self.style(valign="vcenter", align="right", text_wrap=False, font_color="muted", font_size=11, **{key: value for key, value in here.items() if key != "bold"})
        if not block:
            sheet.write_blank(row, COUNT, None, right)
            return unit + 1
        line = self.line(block)
        found = f"'Calc'!$E${line}"
        many = f'LEN({found})-LEN(SUBSTITUTE({found},CHAR(10),""))+1'
        sheet.write_formula(row, COUNT, f'=IF({found}="",{self.length(block)},{many}&IF({many}=1," warning"," warnings"))', right, "")
        sheet.conditional_format(row, COUNT, row, COUNT, {"type": "formula", "criteria": f'={found}<>""', "format": self.red})
        sheet.write_formula(row + 1, NAME, f"=IF({self.unused(block)},0,'Calc'!$D${line})", self.style(bg_color="track", font_size=1, font_color="track", num_format=";;;"), 0)
        hide = self.book.add_format({"bg_color": self.theme["page"]})
        sheet.conditional_format(row + 1, NAME, row + 1, NAME, {"type": "formula", "criteria": f"={self.unused(block)}", "format": hide})
        sheet.conditional_format(row + 1, NAME, row + 1, NAME, {
            "type": "data_bar", "data_bar_2010": True, "bar_only": True, "bar_solid": True, "bar_no_border": True, "bar_color": self.theme["accent"],
            "min_type": "num", "min_value": 0, "max_type": "num", "max_value": block["limit"],
        })
        return unit + 1

    @property
    def red(self):
        self.styles.setdefault("red", self.book.add_format({"font_color": self.theme["bad"], "bold": True}))
        return self.styles["red"]

    def unused(self, block):
        text = f"UPPER('Calc'!$B${self.line(block)})"
        return f"OR({','.join(f'{text}={quoted(phrase)}' for phrase in self.data['about']['unused'])})"

    def length(self, block):
        """What to say about the length of the finished text, as lengthOf in src/page.js."""
        number = f"'Calc'!$D${self.line(block)}"
        return f'IF({self.unused(block)},"Not used",{number}&"/{block["limit"]}")'

    def count(self, sheet, unit, first, last, block, count=1, **options):
        """The length, red when it is over the limit."""
        self.merged(sheet, unit, first, last, count, f"={self.length(block)}", self.style(align="right", font_color="muted", text_wrap=False, **options))
        row = tall(unit)
        sheet.conditional_format(row, first, row, first, {"type": "formula", "criteria": f"='Calc'!$D${self.line(block)}>{block['limit']}", "format": self.red})

    def warn(self, sheet, unit, block, last):
        return self.merged(sheet, unit, LEFT, last, 2, f"=SUBSTITUTE('Calc'!$E${self.line(block)},CHAR(10),\"   •   \")", self.style(font_color="bad", bold=True))

    def line(self, block):
        return self.data["blocks"].index(block) + 2

    def input(self, sheet, unit, first, last, count, label):
        """An empty cell to write in. One with a label is listed in the agent skill."""
        style = self.style(border=1, border_color="edge", indent=1)
        sheet.merge_range(tall(unit), first, tall(unit + count - 1), last, "", style)
        name, cell = sheet.get_name(), xl_rowcol_to_cell(tall(unit), first)
        if label:
            self.cells.append((name, label, cell))
            self.starts.setdefault(name, cell)
        return f"'{name}'!{xl_rowcol_to_cell(tall(unit), first, True, True)}"

    def block(self, block):
        sheet = self.sheets[block["id"]]
        self.title(sheet, block["name"], RIGHT - 1)
        self.count(sheet, 0, RIGHT, MARK2, block, 2, valign="vcenter", font_size=14)
        summary = f"{block['summary']} {block['cite']}"
        unit = self.merged(sheet, 2, LEFT, MARK2, units(summary, 78), summary, self.style(font_color="muted"), block["url"])
        unit = self.warn(sheet, unit, block, MARK2)
        if block["kind"] == "area":
            unit = self.statements(sheet, block, unit)
        else:
            unit = self.head(sheet, unit, LEFT, "Text")
            count = 2 if block["kind"] == "stratification" else 6
            self.finals[block["id"]] = self.input(sheet, unit, LEFT, MARK2, count, "Text")
            if block["kind"] == "stratification":
                sheet.data_validation(tall(unit), LEFT, tall(unit), LEFT, {"validate": "list", "source": block["phrases"], "show_error": False})
            unit += count + 1
            if block["phrases"]:
                unit = self.head(sheet, unit, LEFT, "Wording from the AFI")
                for phrase in block["phrases"]:
                    unit = self.merged(sheet, unit, LEFT, MARK2, units(phrase, 78), phrase, self.ruled())
        self.used[sheet.get_name()] = max(unit, self.reference(sheet, block))

    def reference(self, sheet, block):
        """The rules, qualities and examples, beside the writing."""
        unit = self.head(sheet, 0, SIDE, "Rules")
        for rule in (rule for rule in self.data["rules"] if block["id"] in rule["blocks"]):
            count = max(units(rule["text"], 40), units(rule["cite"], 16))
            self.cite(sheet, unit, SIDE2, rule, count)
            unit = self.merged(sheet, unit, SIDE, SIDE, count, rule["text"], self.ruled())
        for quality in block["qualities"]:
            unit = self.head(sheet, unit + 1, SIDE, quality["name"])
            for text, color in ((quality["definition"], "ink"), (f"Verbs: {', '.join(quality['verbs'])}", "muted")):
                unit = self.merged(sheet, unit, SIDE, SIDE2, units(text, 57), text, self.style(font_color=color))
        if block["qualities"]:
            for source in self.data["sources"]:
                if "verbs" in source:
                    unit = self.merged(sheet, unit, SIDE, SIDE2, 1, f"Verbs from {source['verbs']}", self.style(font_color="accent", underline=1), source["url"])
        unit = self.head(sheet, unit + 1, SIDE, f"Example{'s' if len(block['examples']) > 1 else ''}")
        self.merged(sheet, unit - 1, SIDE2, SIDE2, 1, block["examples_from"], self.style(font_color="accent", underline=1, text_wrap=False), block["examples_url"])
        for example in block["examples"]:
            unit = self.merged(sheet, unit, SIDE, SIDE2, units(example, 55), example, self.ruled())
        return unit

    def statements(self, sheet, block, unit):
        name, ends = sheet.get_name(), {}
        right = self.style(align="right", font_color="muted")
        for n in (1, 2):
            self.head(sheet, unit, LEFT, f"Statement {n}")
            text = self.input(sheet, unit + 1, LEFT, MARK2, 3, f"Statement {n}")
            ends[n] = f"TRIM({swap(text, SPACES)})"
            sheet.write_formula(tall(unit), MARK2, f"=LEN({ends[n]})", right, 0)
            unit += 4
            for (_, label), column in zip(self.working, (LEFT, RIGHT)):
                sheet.write_string(tall(unit), column, label, self.style(font_color="muted"))
                self.input(sheet, unit + 1, column, column + 1, 2, None)
            unit += 3
            sheet.write_string(tall(unit), LEFT, "Qualities shown", self.style(font_color="muted"))
            for i, quality in enumerate(block["qualities"]):
                row, column = tall(unit + 1 + i // 2), (LEFT, RIGHT)[i % 2]
                sheet.write_string(row, column, quality["name"], self.style())
                sheet.insert_checkbox(row, column + 1, False, self.style(align="center", font_color="accent"))
            unit += 2 + ceil(len(block["qualities"]) / 2)
        sheet.write_string(tall(unit), LEFT, "Statement 1 first", self.style())
        sheet.insert_checkbox(tall(unit), MARK, True, self.style(align="center", font_color="accent"))
        self.cells.append((name, "Statement 1 first", xl_rowcol_to_cell(tall(unit), MARK)))
        order = f"'{name}'!{xl_rowcol_to_cell(tall(unit), MARK, True, True)}"
        self.finals[block["id"]] = f"IF({order},{ends[1]}&\" \"&{ends[2]},{ends[2]}&\" \"&{ends[1]})"
        return unit + 1

    def calculate(self):
        """Columns: block, finished text, its words, length, warnings; then two for each check."""
        checks, needles = self.data["checks"], len(self.data["blocks"]) + 4
        plain = self.book.add_format()
        ranges = {}
        for column, check in enumerate(checks):
            for i, word in enumerate(check["words"]):
                self.calc.write_string(needles + i, column * 2, word["find"], plain)
                self.calc.write_string(needles + i, column * 2 + 1, word["show"], plain)
            ranges[check["id"]] = xl_col_to_name(column * 2), xl_col_to_name(column * 2 + 1)
        first = 5
        for column, title in enumerate(["Block", "Finished text", "Words", "Length", "Warnings"]):
            self.calc.write_string(0, column, title)
        for block in self.data["blocks"]:
            line = self.line(block)
            row = line - 1
            text, spaced, length = f"$B${line}", f"$C${line}", f"$D${line}"
            self.calc.write_string(row, 0, block["name"])
            self.calc.write_formula(row, 1, f"=TRIM({swap(self.finals[block['id']], SPACES)})")
            marks = swap(f"LOWER({text})", [quoted(mark) for mark in PUNCTUATION] + ["CHAR(34)"])
            self.calc.write_formula(row, 2, f'=" "&TRIM({marks})&" "')
            self.calc.write_formula(row, 3, f"=LEN({text})", None, 0)
            for i, check in enumerate(checks):
                hit = first + i * 2
                if block["id"] not in check["blocks"]:
                    continue
                self.calc.write_string(0, hit, check["id"])
                # Exact words are listed first, so each kind is one unbroken range.
                parts = []
                for kind in (True, False):
                    chosen = [n for n, word in enumerate(check["words"]) if word["exact"] is kind]
                    if not chosen:
                        continue
                    where = f"LOWER({text})" if kind else swap(spaced, [quoted(f" {p} ") for p in check["allow"]], '" | "')
                    parts.append((chosen, where))
                found = '""'
                f, s = ranges[check["id"]]
                for chosen, where in reversed(parts):
                    low, high = needles + chosen[0] + 1, needles + chosen[-1] + 1
                    found = f"IFERROR(INDEX(${s}${low}:${s}${high},MATCH(TRUE,ISNUMBER(FIND(${f}${low}:${f}${high},{where})),0)),{found})"
                found = f'IF({found}="","!","")' if check["missing"] else found
                self.calc.write_array_formula(row, hit, row, hit, f'{{=IF({text}="","",{found})}}', None, "")
                cell = xl_rowcol_to_cell(row, hit, True, True)
                cite = quoted(f" ({check['cite']})") if check["cite"] else '""'
                self.calc.write_formula(row, hit + 1, f'=IF({cell}="","",{quoted(check["text"])}&IF({cell}="!","",": "&{cell})&{cite})', None, "")
            messages = [xl_rowcol_to_cell(row, first + i * 2 + 1, True, True) for i, check in enumerate(checks) if block["id"] in check["blocks"]]
            over = f'IF({length}>{block["limit"]},{length}-{block["limit"]}&" over the limit ({block["limit_from"]})","")'
            self.calc.write_formula(row, 4, f"=TEXTJOIN(CHAR(10),TRUE,{over},{','.join(messages)})", None, "")

    def views(self):
        sheet, unit = self.report, self.title(self.report, "Report", MARK)
        for block in self.data["blocks"]:
            self.count(sheet, unit, MARK, MARK, block, top=1, top_color="line")
            unit = self.merged(sheet, unit, LEFT, LEFT, 1, block["name"], self.ruled(bold=True, font_size=13, font_color="accent"), f"internal:'{block['name']}'!{self.starts[block['name']]}")
            unit = self.merged(sheet, unit, LEFT, MARK, units("x" * block["limit"], 88), f"='Calc'!$B${self.line(block)}", self.style())
            unit = self.warn(sheet, unit, block, MARK)
        sheet.set_portrait()
        self.used["Report"] = unit

        self.title(self.notes_sheet, "Notes", LEFT)
        sheet, unit = self.notes_sheet, 2
        sheet.merge_range(tall(unit), LEFT, tall(unit + 17), LEFT, "", self.style(border=1, border_color="edge", indent=1))
        self.cells.append(("Notes", "Notes", xl_rowcol_to_cell(tall(unit), LEFT)))
        self.used["Notes"] = unit + 18

        sheet, about = self.rules, self.data["about"]
        unit = self.title(sheet, "Rules", RIGHT)
        unit = self.merged(sheet, unit, LEFT, RIGHT, 1, f"{about['edition']}. Checked {about['checked']}.", self.style(font_color="muted"), self.data["sources"][0]["url"]) + 1
        group = None
        for rule in sorted(self.data["rules"], key=lambda rule: rule["order"]):
            if rule["group"] != group:
                unit += 1 if group else 0
                group = rule["group"]
                sheet.write_string(tall(unit), RIGHT, "AFI text", self.style(font_color="muted"))
                unit = self.head(sheet, unit, LEFT, group)
            count = max(units(rule["text"], 50), units(rule["quote"], 66), units(rule["cite"], 23))
            self.cite(sheet, unit, MARK, rule, count)
            self.merged(sheet, unit, RIGHT, RIGHT, count, rule["quote"], self.ruled(font_color="muted"))
            unit = self.merged(sheet, unit, LEFT, LEFT, count, rule["text"], self.ruled())
        unit = self.head(sheet, unit + 1, LEFT, "Character limits")
        unit = self.merged(sheet, unit, LEFT, RIGHT, units(about["limits"], 138), about["limits"], self.style())
        for source in self.data["sources"]:
            if "limits" in source:
                unit = self.merged(sheet, unit, LEFT, LEFT, 1, source["limits"], self.style(font_color="accent", underline=1), source["url"])
        self.used["Rules"] = unit

        sheet, unit = self.sources, self.title(self.sources, "Sources", RIGHT)
        for source in self.data["sources"]:
            count = max(units(source["name"], 42), units(source["note"], 54), units(source["url"], 48))
            self.merged(sheet, unit, MARK, MARK, count, source["note"], self.ruled())
            self.merged(sheet, unit, RIGHT, RIGHT, count, source["url"], self.ruled(font_color="accent", underline=1), source["url"])
            unit = self.merged(sheet, unit, LEFT, LEFT, count, source["name"], self.ruled(bold=True))
        unit = self.merged(sheet, unit + 1, LEFT, RIGHT, units(about["scope"], 150), about["scope"], self.style())
        sheet.write_string(tall(unit), LEFT, "Unofficial. Newest version:", self.style())
        self.merged(sheet, unit, MARK, RIGHT, 1, about["site"], self.style(font_color="accent", underline=1), about["site"])
        self.used["Sources"] = unit + 1

    def build(self):
        self.starts, self.used = {}, {}     # sheet name: its first cell to write in, and its length in units
        for block in self.data["blocks"]:
            self.block(block)
        self.views()
        for sheet in (*self.sheets.values(), self.report, self.notes_sheet, self.rules, self.sources):
            self.frame(sheet, self.used[sheet.get_name()])
        self.calculate()
        self.sheets[self.data["blocks"][0]["id"]].activate()
        self.book.close()
        return self.cells


def build(path, data, theme, working, writers):
    return Workbook(path, data, theme, working, writers).build()
