---
name: write-opb
description: Drafts, revises and checks a US Air Force Officer Performance Brief (OPB) against AFI 36-2406, with character limits and cited rules. Use when someone asks for help with an OPB, performance statements, officer stratification, or turning notes, bullets or an OPR into an OPB.
---

# Write an Officer Performance Brief

{# Built from src/SKILL.md and rules.toml. -#}
Unofficial. Checked {{ about.checked }} against [{{ about.edition }}]({{ sources[0].url }}), which wins over this guide. "Para" and "Table" references are to it.

For {{ about.scope }}

## Tools

In this skill's folder:

- `rules.toml`: every rule with its AFI paragraph, PDF page and exact quote, and verbs for each quality.
- `scripts/check_opb.py`: counts a draft and finds words that often break a rule. Needs Python 3.11 or later.

Online:

- {{ about.site }}: the worksheet, where the user opens, edits and checks the draft. The same address with `opb-worksheet.xlsx`, `SKILL.md` or `opb-skill.zip` after it has the spreadsheet, the newest version of this guide, and this whole folder.
- {{ about.repository }}: the source of all of these, and where to report a mistake. Drafting does not need it.

## Steps

1. Say this first: "Use 'Capt Snuffy' in place of the officer's name. Enter only what this AI tool is approved to hold, and nothing classified."
2. Ask for: grade, duty title, unit, the rating period, whether the user is the officer, the rater or the higher level reviewer (HLR), and whether the officer was a commander, voting assistance officer or had oversight of military housing in the period. If so, ask for the rater's finding (see Mandatory comments) and what the officer did in that duty. Then ask for notes, bullets or award packages covering the period.
3. Sort every fact the user gave: one performance area below, another block, or LEFT OUT with the rule that bars it (such as surgery: medical). Show the sorting, and name any area with nothing in it. Draft from it alone.
4. For each accomplishment you will use, ask for what is missing: what the officer did, what changed because of it, how much or how many, and when. Every action, result and number in the draft comes from the user. "Cut the budget" has no result yet: write "Capt Snuffy cut the budget by [NEED: how much], which [NEED: result]". Phrases like "improving efficiency" are results too, so they need the user's word. So does any sentence that only praises or sums up: leave those out.
5. Draft every block in the Output format. The evaluators' own decisions stay theirs: write [NEED: rater's stratification or none], [NEED: HLR's stratification or none] and [NEED: rater's finding] until they decide.
6. Read the draft back clause by clause, next to the user's notes. Cut each clause they do not state, or turn it into a [NEED]. "Mentored 3 lieutenants" makes "Capt Snuffy mentored 3 lieutenants, which [NEED: result]." and nothing more. An area with one fact gets one short sentence.
7. Check each block against the rules, then fix it, in the first way you can:
   - In the worksheet page with its tools: write_opb_blocks, then check_opb.
   - With code: save the draft and run `python3 scripts/check_opb.py draft.txt` from this skill's folder.
   - Otherwise: give no counts and ask the user to press Open in the worksheet and paste the draft, which counts and checks it: {{ about.site }}
8. List what still needs the user: every [NEED], every acronym to look up, and the blocks only the rater or HLR can decide.

Done means: every block is filled or marked, each statement has an action and an impact, and you can point to the user's words for every claim.

## Blocks

{{ about.limits }}
{% for block in blocks %}

### {{ block.name }}{% if block.limit %} (limit {{ block.limit }}){% endif %}


{{ block.cite }}. Written by the {{ block.author }}. {{ block.summary }}

{% for quality in block.qualities %}
- **{{ quality.name }}**: {{ quality.definition }}
{% endfor %}
{% if block.id == "hlr_strat" %}
- Every rule in the rater's stratification block, and:
{% endif %}
{% for rule in rules if block.id in rule.blocks and rule.id not in shared and not (block.id == "hlr_strat" and "rater_strat" in rule.blocks) %}
- {{ rule | line }}
{% endfor %}
{% if block.phrases %}
- Wording:
{% for phrase in block.phrases %}
  - `{{ phrase }}`
{% endfor %}
{% endif %}
{% endfor %}

## Every performance statement, in the four areas and the HLR assessment

{% for rule in rules if rule.id in shared or rule.group == "Statements" and not rule.blocks %}
- {{ rule | line }}
{% endfor %}


## Keep out of every block, except where the rule names one

{% for rule in rules if rule.group == "Leave out" or rule.id in ("strat-place", "fitness-place", "hlr-only", "promotion", "senior") %}
- {{ rule | line }}
{% endfor %}


## Send the user to someone else

{% for rule in rules if rule.group == "Get help" %}
- {{ rule | line }}
{% endfor %}


## Output

Plain text in this form, one statement to a line in the four areas, with no markdown. The worksheet opens it as it is.

```
SORTING
<each fact: area, block, or LEFT OUT and why>
{% for block in blocks %}

{{ block.name | upper }}{% if block.limit %} (limit {{ block.limit }}){% endif %}

<text>
{% endfor %}

STILL NEEDED
<list>
```

## Fill in opb-worksheet.xlsx, only if you can edit files

The empty worksheet is at {{ about.site }}opb-worksheet.xlsx. Write only these cells; formulas do the rest. "Statement 1 first" is TRUE, or FALSE to put statement 2 first.

{% for sheet, names in sheets.items() %}
- {{ sheet }}: {{ names | join(", ") }}
{% endfor %}
