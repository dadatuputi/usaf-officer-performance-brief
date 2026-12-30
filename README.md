# Officer Performance Brief (OPB) worksheet

![The web page, open at Executing the Mission](screenshot-page.png)

Write an Air Force Officer Performance Brief against the rules of AFI 36-2406. The worksheet comes in three forms, all built from the same rules:

| Form | Use it for |
| --- | --- |
| [Web page](https://dadatuputi.github.io/usaf-officer-performance-brief/) | Writing in a browser. Download it from its Sources and downloads section to work offline: it is one file. |
| [Spreadsheet](https://dadatuputi.github.io/usaf-officer-performance-brief/opb-worksheet.xlsx) | Writing in Excel 2019 or later. |
| [Agent skill](skills/write-opb/SKILL.md) | Drafting with an AI agent, which gives you text the web page can open. |

It covers Air Force officers in the Regular Air Force, Reserve and Air National Guard, not the Space Force. It is unofficial, and the AFI wins over it. The rules were last checked on 27 December 2026 against AFI 36-2406 of 22 August 2025, with Change 1 (27 May 2026) and AFGM2026-01 (7 August 2026).

## Write an OPB

1. Work through the blocks in order. Each has its rules with their AFI paragraphs, an example and a character count.
2. In the four performance areas, write one or two statements. The Action and Impact boxes are for working out a statement and do not go in the report, and neither do your notes.
3. Look at the warnings. They name words that often break a rule, such as "#" outside a stratification block, but they cannot find every problem.
4. Check the Report, then copy each block into [myEval](https://myfss.us.af.mil/USAFCommunity/s/usaf-evaluation-management).

The web page sends nothing anywhere and keeps nothing you type after you close it. **Save** writes your draft to a text file, and **Open** reads it back.

## Use an AI agent

In any chat: open the Report on the web page, press **Copy for an AI agent**, and paste. That gives the agent the guide and your draft so far.

To install it once instead:

| Agent | Install |
| --- | --- |
| Claude Code | `/plugin install opb --marketplace dadatuputi/usaf-officer-performance-brief` |
| Codex | `codex plugin marketplace add dadatuputi/usaf-officer-performance-brief`, then `codex plugin add opb@usaf-opb` |
| Others that read [Agent Skills](https://agentskills.io) | Unzip [opb-skill.zip](https://dadatuputi.github.io/usaf-officer-performance-brief/opb-skill.zip) into the agent's skills folder |

Then ask for help with your OPB and give it your notes for the rating period. On the web page, press **Open** and paste the answer, and the page counts and checks it.

Use "Capt Snuffy" in place of the real name, enter only what the AI tool is approved to hold, and check every fact and number yourself.

## Change the rules

Everything comes from [rules.toml](skills/write-opb/rules.toml). Each rule has its paragraph, its page, an exact quote from the AFI, and the blocks it applies to.

```
pip install -r requirements.txt
python build.py                        # writes _site/ and skills/write-opb/SKILL.md
python check_quotes.py afi36-2406.pdf  # finds quotes that changed or moved
```

To test, also `pip install -r requirements-test.txt`, install LibreOffice, and run `python -m pytest tests`. `SHOTS=<folder>` saves a screenshot of every view.

GitHub Actions builds and tests all three forms on every pull request, and publishes them when a change reaches master.

## References

- [AFI 36-2406, Officer and Enlisted Evaluation Systems](https://static.e-publishing.af.mil/production/1/af_a1/publication/afi36-2406/afi36-2406.pdf)
- [AF Form 715](https://static.e-publishing.af.mil/production/1/af_a1/form/af715/af715.pdf), the source of the 450 and 45 character limits. It opens only in Adobe Acrobat or Reader.
- [OPB overview (2023)](guidance/2023-opb-worksheet-overview.pdf), the source of the 350 and 250 character limits
- [AFH 33-337, The Tongue and Quill](https://static.e-publishing.af.mil/production/1/saf_aa/publication/afh33-337/afh33-337.pdf#page=258), page 250, and the [2005 Reserve writing guide](https://www.afmentor.com/afwriting/guides/hqAFR-PC_EPR-OPR-PRF_Guide-Nov05.pdf#page=18), page 16, the sources of the verbs
- [ALQ writing guide (2023)](guidance/2023-alq-writing-guide.pdf)
- [ALQ foundational changes (2023)](guidance/2023-alq-evaluation-foundational-changes.pdf)

The 2023 guides still say "Inclusion & Teamwork" for what is now "Collaboration".

## Versions

- Unreleased: web page, agent skill, stratification and mandatory comments, warnings, and one set of cited rules for August 2026
- [v2025.1](../../releases/tag/v2025.1): the original spreadsheet

Bug reports and suggestions are welcome as GitHub issues or pull requests.

See also [aflink](https://aflink.us/), Air Force links that need no CAC, and [Narrative Buddy](https://narrative-buddy.com/), an AI narrative statement writer.
