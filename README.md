# Officer Performance Brief (OPB) worksheet

![The web page, open at Executing the Mission](screenshot-page.png)

Write an Air Force Officer Performance Brief against the rules of AFI 36-2406. The worksheet comes in three forms, all built from the same rules:

| Form | Use it for |
| --- | --- |
| [Web page](https://dadatuputi.github.io/usaf-officer-performance-brief/) | Writing in a browser. Download it from its Sources and downloads section to work offline: it is one file. |
| [Spreadsheet](https://dadatuputi.github.io/usaf-officer-performance-brief/opb-worksheet.xlsx) | Writing in Excel 2019 or later. |
| [AI agent guide](https://dadatuputi.github.io/usaf-officer-performance-brief/opb-agent-guide.txt) | Giving to an AI agent, which drafts text the web page can open. |

It covers Air Force officers in the Regular Air Force, Reserve and Air National Guard, not the Space Force. It is unofficial, and the AFI wins over it. The rules were last checked on 27 December 2026 against AFI 36-2406 of 22 August 2025, with Change 1 (27 May 2026) and AFGM2026-01 (7 August 2026).

## Write an OPB

1. Work through the blocks in order. Each has its rules with their AFI paragraphs, an example and a character count.
2. In the four performance areas, write one or two statements. The Action, Impact and Notes boxes are for working out a statement and do not go in the report.
3. Look at the warnings. They name words that often break a rule, such as "#" outside a stratification block, but they cannot find every problem.
4. Check the Report, then copy each block into [myEval](https://myfss.us.af.mil/USAFCommunity/s/usaf-evaluation-management).

The web page sends nothing anywhere and keeps nothing after you close it. **Save** writes your draft to a text file, and **Open** reads it back.

## Use an AI agent

1. On the web page, open the Report, press **Copy for an AI agent**, and paste into the chat. That gives the agent the guide and your draft so far. Or upload the guide: GenAI.mil accepts a `.txt` file.
2. Ask: "Follow this guide and help me write an OPB." Then give it your notes for the rating period.
3. On the web page, press **Open** and paste the answer. The page counts and checks it.

An assistant built into the browser can read the guide, write blocks and check them on the page itself, where the browser supports [WebMCP](https://developer.chrome.com/docs/ai/webmcp), a trial in Chrome. An agent that runs code can use the rules and checks in `rules.json`, and `llms.txt` points agents that find the site to all of this.

Use "Capt Snuffy" in place of the real name, enter only what the AI tool is approved to hold, and check every fact and number yourself.

## Change the rules

Everything comes from [rules.toml](rules.toml). Each rule has its paragraph, an exact quote from the AFI, and the blocks it applies to.

```
pip install -r requirements.txt
python build.py                        # writes _site/
python check_quotes.py afi36-2406.pdf  # finds quotes that changed or moved
```

GitHub Actions builds and tests all three forms on every pull request, and publishes them when a change reaches master.

## References

- [AFI 36-2406, Officer and Enlisted Evaluation Systems](https://static.e-publishing.af.mil/production/1/af_a1/publication/afi36-2406/afi36-2406.pdf)
- [OPB overview (2023)](guidance/2023-opb-worksheet-overview.pdf), the source of the 350 and 250 character limits
- [ALQ writing guide (2023)](guidance/2023-alq-writing-guide.pdf)
- [ALQ foundational changes (2023)](guidance/2023-alq-evaluation-foundational-changes.pdf)

The 2023 guides still say "Inclusion & Teamwork" for what is now "Collaboration".

## Versions

- Unreleased: web page, AI agent guide, stratification and mandatory comments, warnings, and one set of cited rules for August 2026
- [v2025.1](../../releases/tag/v2025.1): the original spreadsheet

Bug reports and suggestions are welcome as GitHub issues or pull requests.

See also [aflink](https://aflink.us/), Air Force links that need no CAC, and [Narrative Buddy](https://narrative-buddy.com/), an AI narrative statement writer.
