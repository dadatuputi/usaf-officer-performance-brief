"""Write opb-worksheet.xlsx: one sheet for each block, then the same views as the web page.

The Calc sheet is hidden. It holds the finished text of each block and the
formulas that count and check it the way src/page.js does.
"""
from math import ceil

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name, xl_rowcol_to_cell

from check_opb import PUNCTUATION

SPACES = ["CHAR(9)", "CHAR(10)", "CHAR(13)"]
LEFT, MARK, RIGHT, MARK2 = 1, 2, 4, 5  # columns B, C, E and F


def swap(text, old, new='" "'):
    for item in old:
        text = f"SUBSTITUTE({text},{item},{new})"
    return text


def quoted(text):
    return '"' + text.replace('"', '""') + '"'


def height(text, width):
    """Points for wrapped text in a column about `width` characters wide."""
    lines = sum(max(1, ceil(len(line) / width)) for line in text.split("\n"))
    return 15.5 * lines + 6


class Workbook:
    def __init__(self, path, data, theme, working):
        self.data, self.theme, self.working = data, theme, working
        self.book = xlsxwriter.Workbook(path, {"use_future_functions": True, "strings_to_urls": False})
        self.book.set_properties({"title": data["about"]["title"], "comments": data["about"]["edition"]})
        self.cells = []     # what an agent may fill in: sheet, label, cell
        self.finals = {}    # block id: formula for its finished text
        self.styles = {}
        self.sheets = {block["id"]: self.sheet(block["name"]) for block in data["blocks"]}
        self.report = self.sheet("Report", [2, 100, 14, 2])
        self.notes_sheet = self.sheet("Notes", [2, 100, 14, 2])
        self.rules = self.sheet("Rules", [2, 62, 26, 80, 2])
        self.sources = self.sheet("Sources", [2, 46, 66, 60, 2])
        self.calc = self.book.add_worksheet("Calc")
        self.calc.hide()

    def style(self, fill="well", **options):
        key = (fill, *sorted(options.items()))
        if key not in self.styles:
            base = {"font_name": "Calibri", "font_size": 12, "font_color": self.theme["ink"], "bg_color": self.theme[fill], "valign": "top", "text_wrap": True}
            options = {name: self.theme.get(value, value) if "color" in name else value for name, value in options.items()}
            self.styles[key] = self.book.add_format(base | options)
        return self.styles[key]

    def box(self, fill, **options):
        return self.style(fill, border=1, border_color="line", **options)

    def sheet(self, name, widths=(2, 56, 18, 2, 56, 18, 2)):
        sheet = self.book.add_worksheet(name)
        sheet.hide_gridlines(2)
        sheet.set_column(0, 16383, 9, self.style("chrome"))
        for column, width in enumerate(widths):
            sheet.set_column(column, column, width, self.style("chrome"))
        sheet.set_tab_color(self.theme["bar"])
        sheet.freeze_panes(1, 0)
        sheet.set_landscape()
        sheet.fit_to_pages(1, 0)
        return sheet

    def bar(self, sheet, title, last):
        sheet.set_row(0, 30, self.style("bar"))
        sheet.write(0, LEFT, title, self.style("bar", bold=True, font_size=16, font_color="on_bar", valign="vcenter", text_wrap=False))
        sheet.write_blank(0, last, None, self.style("bar"))

    def cite(self, sheet, row, column, rule):
        """The citation, linked to its page of the AFI."""
        if rule["url"]:
            sheet.write_url(row, column, rule["url"], self.box("rule", font_color="accent", underline=1), rule["cite"])
        else:
            sheet.write_string(row, column, "Advice", self.box("rule", font_color="muted"))

    def wide(self, sheet, row, text, style, last=MARK2, width=140, url=""):
        """One cell across the sheet, tall enough for its text."""
        sheet.merge_range(row, LEFT, row, last, "", style)
        write = sheet.write_formula if text.startswith("=") else sheet.write_string
        if url:
            sheet.write_url(row, LEFT, url, style, text)
        else:
            write(row, LEFT, text, style)
        if not text.startswith("="):
            sheet.set_row(row, height(text, width))

    def head(self, sheet, row, text, last=MARK2):
        for column in range(LEFT, last + 1):
            sheet.write_blank(row, column, None, self.style("chrome", bold=True))
        sheet.write(row, LEFT, text, self.style("chrome", bold=True, font_size=13, text_wrap=False))

    def count(self, sheet, row, column, block, on_bar=False):
        """The length of the finished text, red when it is over the limit."""
        number = f"'Calc'!$D${self.line(block)}"
        form = f'0"/{block["limit"]}"' if block["limit"] else "0"
        style = self.style("bar", font_color="on_bar", bold=True, num_format=form, align="right", valign="vcenter") if on_bar else self.style("chrome", num_format=form, align="right", bold=True)
        sheet.write_formula(row, column, f"={number}", style)
        if block["limit"]:
            over = self.book.add_format({"bg_color": self.theme["bad"], "font_color": "#ffffff", "bold": True})
            sheet.conditional_format(row, column, row, column, {"type": "cell", "criteria": ">", "value": block["limit"], "format": over})

    def warn(self, sheet, row, block, last=MARK2):
        cell = f"'Calc'!$E${self.line(block)}"
        self.wide(sheet, row, f'=SUBSTITUTE({cell},CHAR(10),"   •   ")', self.style("chrome", font_color="bad", bold=True), last)
        sheet.set_row(row, 52)
        flag = self.book.add_format({"bg_color": self.theme["bad_well"]})
        sheet.conditional_format(row, LEFT, row, last, {"type": "formula", "criteria": f'={cell}<>""', "format": flag})

    def line(self, block):
        return self.data["blocks"].index(block) + 2

    def input(self, sheet, row, column, label, tall, last=None):
        """An empty cell to write in. One with a label is listed in the agent guide."""
        style = self.box("input", font_name="Consolas")
        if last:
            sheet.merge_range(row, column, row, last, "", style)
        else:
            sheet.write_blank(row, column, None, style)
        sheet.set_row(row, tall)
        cell = xl_rowcol_to_cell(row, column)
        if label:
            self.cells.append((sheet.get_name(), label, cell))
        return f"'{sheet.get_name()}'!{xl_rowcol_to_cell(row, column, True, True)}"

    def block(self, block):
        sheet = self.sheets[block["id"]]
        self.bar(sheet, block["name"], MARK2)
        self.count(sheet, 0, MARK2, block, on_bar=True)
        self.wide(sheet, 1, f"{block['summary']} {block['cite']}", self.style("chrome", font_color="muted"), url=block["url"])
        self.warn(sheet, 2, block)
        row = 3
        if block["kind"] == "area":
            row = self.statements(sheet, block, row)
        else:
            self.head(sheet, row, "Text")
            cell = self.input(sheet, row + 1, LEFT, "Text", 120 if block["limit"] else 40, MARK2)
            self.finals[block["id"]] = cell
            row += 3
            if block["kind"] == "stratification":
                sheet.data_validation(row - 2, LEFT, row - 2, LEFT, {"validate": "list", "source": block["phrases"], "show_error": False})
            if block["phrases"]:
                self.head(sheet, row, "Wording from the AFI")
                for phrase in block["phrases"]:
                    row += 1
                    self.wide(sheet, row, phrase, self.box("well", font_name="Consolas"))
                row += 2
        self.head(sheet, row, "Rules")
        for rule in (rule for rule in self.data["rules"] if block["id"] in rule["blocks"]):
            row += 1
            sheet.merge_range(row, LEFT, row, RIGHT, "", self.box("rule"))
            sheet.write_string(row, LEFT, rule["text"], self.box("rule"))
            self.cite(sheet, row, MARK2, rule)
            sheet.set_row(row, max(height(rule["text"], 125), height(rule["cite"], 17)))
        row += 2
        if block["qualities"]:
            self.head(sheet, row, "Airman Leadership Qualities")
            for quality in block["qualities"]:
                row += 1
                left = f"{quality['name']}\n{quality['definition']}"
                sheet.merge_range(row, LEFT, row, MARK, "", self.box("well"))
                sheet.write_rich_string(row, LEFT, self.style(bold=True), quality["name"], self.style(), f"\n{quality['definition']}", self.box("well"))
                sheet.merge_range(row, MARK + 1, row, MARK2, "", self.box("well"))
                verbs = f"Verbs: {', '.join(quality['verbs'])}"
                sheet.write_string(row, MARK + 1, verbs, self.box("well"))
                sheet.set_row(row, max(height(left, 62), height(verbs, 66)))
            for source in self.data["sources"]:
                if "verbs" in source:
                    row += 1
                    self.wide(sheet, row, f"Verbs from {source['verbs']}", self.style("chrome", font_color="accent", underline=1), url=source["url"])
            row += 2
        self.head(sheet, row, f"Example{'s' if len(block['examples']) > 1 else ''}, {block['examples_from']}")
        for example in block["examples"]:
            row += 1
            self.wide(sheet, row, example, self.box("example", font_name="Consolas"), width=105)

    def statements(self, sheet, block, row):
        ends = {}
        order = xl_rowcol_to_cell(row, MARK, True, True)
        sheet.write(row, LEFT, "Statement 1 first", self.style("chrome", align="right"))
        sheet.insert_checkbox(row, MARK, True, self.box("input", align="center"))
        name = sheet.get_name()
        self.cells.append((name, "Statement 1 first", xl_rowcol_to_cell(row, MARK)))
        top = row + 1
        for n, column, mark in ((1, LEFT, MARK), (2, RIGHT, MARK2)):
            row = top
            sheet.write(row, column, f"Statement {n}", self.style("chrome", bold=True, font_size=13))
            text = self.input(sheet, row + 1, column, f"Statement {n}", 130)
            clean = f"TRIM({swap(text, SPACES)})"
            sheet.write_formula(row, mark, f"=LEN({clean})", self.style("chrome", align="right", font_color="muted"))
            ends[n] = clean
            row += 2
            sheet.write(row, column, "Qualities shown", self.style("chrome", bold=True))
            for quality in block["qualities"]:
                row += 1
                sheet.write(row, column, quality["name"], self.box("well"))
                sheet.insert_checkbox(row, mark, False, self.box("input", align="center"))
            for _, label in self.working:
                sheet.write(row + 1, column, label, self.style("chrome", bold=True))
                self.input(sheet, row + 2, column, None, 62)
                row += 2
        self.finals[block["id"]] = f"IF('{name}'!{order},{ends[1]}&\" \"&{ends[2]},{ends[2]}&\" \"&{ends[1]})"
        return row + 2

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
            over = f'IF({length}>{block["limit"]},{length}-{block["limit"]}&" over the limit","")' if block["limit"] else '""'
            self.calc.write_formula(row, 4, f"=TEXTJOIN(CHAR(10),TRUE,{over},{','.join(messages)})", None, "")

    def views(self):
        sheet = self.report
        self.bar(sheet, "Report", 2)
        row = 1
        for block in self.data["blocks"]:
            line = self.line(block)
            sheet.write_url(row, 1, f"internal:'{block['name']}'!B1", self.style("chrome", bold=True, font_size=13, font_color="accent"), block["name"])
            self.count(sheet, row, 2, block)
            sheet.merge_range(row + 1, 1, row + 1, 2, "", self.box("well", font_name="Consolas"))
            sheet.write_formula(row + 1, 1, f"='Calc'!$B${line}", self.box("well", font_name="Consolas"), "")
            sheet.set_row(row + 1, 78 if block["limit"] else 24)
            self.warn(sheet, row + 2, block, 2)
            sheet.set_row(row + 2, 50)
            row += 3
        sheet.set_portrait()
        sheet.print_area(0, 0, row, 3)

        self.bar(self.notes_sheet, "Notes", 2)
        self.input(self.notes_sheet, 1, 1, "Notes", 400, 2)

        sheet, about = self.rules, self.data["about"]
        self.bar(sheet, "Rules", 3)
        sheet.write(1, 1, f"{about['edition']}. Checked {about['checked']}.", self.style("chrome", text_wrap=False))
        row, group = 2, None
        for rule in sorted(self.data["rules"], key=lambda rule: rule["order"]):
            if rule["group"] != group:
                group = rule["group"]
                self.head(sheet, row, group, 3)
                sheet.write(row, 3, "AFI text", self.style("chrome", bold=True))
                row += 1
            sheet.write_string(row, 1, rule["text"], self.box("rule"))
            self.cite(sheet, row, 2, rule)
            sheet.write_string(row, 3, rule["quote"], self.box("well", font_color="muted"))
            sheet.set_row(row, max(height(rule["text"], 60), height(rule["quote"], 80), height(rule["cite"], 25)))
            row += 1
        self.head(sheet, row, "Character limits", 3)
        self.wide(sheet, row + 1, about["limits"], self.box("well"), 3, 160)

        sheet = self.sources
        self.bar(sheet, "Sources", 3)
        for row, source in enumerate(self.data["sources"], 1):
            sheet.write_string(row, 1, source["name"], self.box("well", bold=True))
            sheet.write_string(row, 2, source["note"], self.box("well"))
            sheet.write_url(row, 3, source["url"], self.box("well", font_color="accent", underline=1), source["url"])
            sheet.set_row(row, max(height(source["note"], 64), height(source["url"], 56)))
        self.wide(sheet, row + 2, about["scope"], self.style("chrome"), 3)
        sheet.write(row + 3, 1, "Unofficial. Newest version:", self.style("chrome"))
        sheet.write_url(row + 3, 2, about["site"], self.style("chrome", font_color="accent", underline=1), about["site"])

    def build(self):
        for block in self.data["blocks"]:
            self.block(block)
        self.views()
        self.calculate()
        self.sheets[self.data["blocks"][0]["id"]].activate()
        self.book.close()
        return self.cells


def build(path, data, theme, working):
    return Workbook(path, data, theme, working).build()
