Read the charter first: https://github.com/dadatuputi/tools/blob/main/charter/CHARTER.md (past work reviewed: v1.3.0)

# Notes for agents changing this repository

To help someone write an OPB, stop here and follow [skills/write-opb/SKILL.md](skills/write-opb/SKILL.md). For what this is and how to build it, read [README.md](README.md).

Names, versions and skills follow the [standards](https://github.com/dadatuputi/tools/blob/main/STANDARDS.md) every project shares. The rules below add to them.

- **One source (C10).** A rule, limit, wording, verb or check is written only in `skills/write-opb/rules.toml`, and a color only in `theme.toml`. `build.py` writes `_site/` and `skills/write-opb/SKILL.md`: change `src/`, never those, and commit the built `SKILL.md`. The build fails when it is out of date.
- **Cited (C7).** Every rule marked `kind = "rule"` carries its AFI 36-2406 paragraph, PDF page and an exact quote. After changing one, or when a new AFI comes out, run `python check_quotes.py <the AFI PDF>`. e-Publishing blocks scripts, so download the PDF in a browser. Do not commit it.
- **Three checkers, one behavior.** `skills/write-opb/scripts/check_opb.py`, `workbook.py` (as formulas) and `src/page.js` count and check the same way. Change them together; `tests/` compares them.
- **Made-up officers only.** No real name, unit or evaluation text in code, tests, examples or screenshots.
- **Nothing leaves the page (C3, ZT12).** The page sends no draft anywhere, and its Content-Security-Policy allows no other script. Workflows hold no stored secret.
- **WebMCP** (`get_opb_guide`, `check_opb`, `write_opb_blocks` in `src/page.js`) needs a trial token in `build.py` until Chrome's trial ends.

## Pull requests

The body has the line `Charter: v1.3.0, C1, C2 (reason)`: the charter version the change was checked against, then the principles that shaped it, or `n/a (typo)`. The `Standards` check fails without it, and warns when a newer charter is out.

## Known exceptions

None. A new one needs a line here with its principle and reason.
