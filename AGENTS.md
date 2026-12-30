# Notes for coding agents

- Helping someone write an OPB: follow https://dadatuputi.github.io/usaf-officer-performance-brief/opb-agent-guide.txt, or run `python build.py` and read `_site/opb-agent-guide.txt`.
- `rules.toml` is the only place for a rule, a limit, a wording or a check. `build.py` makes the spreadsheet, the web page and the agent guide from it, so never edit `_site/`.
- Every rule marked `kind = "rule"` carries its AFI 36-2406 paragraph and an exact quote. After changing one, or when a new AFI comes out, run `python check_quotes.py <the AFI PDF>`. e-Publishing blocks scripts, so download the PDF in a browser. Do not commit it.
- The spreadsheet's formulas (`workbook.py`) and the page's script (`src/page.js`) do the same counting and checking. Change both together; `tests/` compares them.
- `llms.txt` ([llmstxt.org](https://llmstxt.org/)) points AI agents that find the site to the guide. `rules.json` gives them the rules and checks as data.
- The page offers `get_opb_guide`, `check_opb` and `write_opb_blocks` to an assistant in the browser (WebMCP). Chrome needs a trial token in `build.py` until the trial ends.
- `theme.toml` holds the colors of both.
- The agent guide is plain ASCII `.txt` because GenAI.mil takes PDF, DOCX and TXT uploads, not Markdown or Excel.
- Test: `pip install -r requirements.txt -r requirements-test.txt && python build.py && python -m pytest tests` (needs LibreOffice). `SHOTS=<folder>` saves a screenshot of every view.
