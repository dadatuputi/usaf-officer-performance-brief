---
name: write-opb
description: Drafts, revises and checks a US Air Force Officer Performance Brief (OPB) against AFI 36-2406, with character limits and cited rules. Use when someone asks for help with an OPB, performance statements, officer stratification, or turning notes, bullets or an OPR into an OPB.
---

# Write an Officer Performance Brief

Unofficial. Checked 27 December 2026 against [AFI 36-2406, 22 August 2025, with Change 1 (27 May 2026) and AFGM2026-01 (7 August 2026)](https://static.e-publishing.af.mil/production/1/af_a1/publication/afi36-2406/afi36-2406.pdf), which wins over this guide. "Para" and "Table" references are to it.

For Air Force officers: Regular Air Force, Reserve and Air National Guard. Not the Space Force.

## Tools

In this skill's folder:

- `rules.toml`: every rule with its AFI paragraph, PDF page and exact quote, and verbs for each quality.
- `scripts/check_opb.py`: counts a draft and finds words that often break a rule. Needs Python 3.11 or later.

Online:

- https://dadatuputi.github.io/usaf-officer-performance-brief/: the worksheet, where the user opens, edits and checks the draft. The same address with `opb-worksheet.xlsx`, `SKILL.md` or `opb-skill.zip` after it has the spreadsheet, the newest version of this guide, and this whole folder.
- https://github.com/dadatuputi/usaf-officer-performance-brief: the source of all of these, and where to report a mistake. Drafting does not need it.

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
   - Otherwise: give no counts and ask the user to press Open in the worksheet and paste the draft, which counts and checks it: https://dadatuputi.github.io/usaf-officer-performance-brief/
8. List what still needs the user: every [NEED], every acronym to look up, and the blocks only the rater or HLR can decide.

Done means: every block is filled or marked, each statement has an action and an impact, and you can point to the user's words for every claim.

## Blocks

The AFI gives no number of characters: comments are "limited to the space provided", and it sets no length for mandatory comments or stratifications. The 350 for each performance area, 350 for mandatory comments and 250 for the HLR assessment come from the Air Force's 2023 OPB overview, which describes the blocks in myEval. The 450 for the duty description and 45 for each stratification are what fits on AF Form 715 (26 March 2026), the offline version. myEval has the final say.

### Duty description (limit 450)

Table 3.1, item 13. Written by the Rater. The position the officer held and the level of responsibility.

- Be specific: level of responsibility, people supervised, dollar value of resources and projects. (Table 3.1, item 13)
- Use plain English, without jargon or topical references. (Table 3.1, item 13)
- Mention an earlier job in the period only if it affects the evaluation. (Table 3.1, item 13)
- For a 365-day extended deployment, use the TDY duty description. (Table 3.1, item 13)
- For a commander, include the total force assigned. A short description of the unit's missions may follow. (Table 3.1, item 13)
- For a colonel in a wing equivalent position designated by the Chief of Staff, start with "wing Equivalent". (Table 3.1, item 13)

### Executing the Mission (limit 350)

Para 1.6.3.12.1. Written by the Rater. Effectively uses knowledge, initiative, and adaptability to produce timely, high quality/quantity results to positively impact the mission.

- **Job Proficiency**: Demonstrates knowledge and professional skill in assigned duties, achieving positive results and impact in support of the mission.
- **Initiative**: Assesses and takes independent or directed action to complete a task or mission that influences the mission or organization.
- **Adaptability**: Adjusts to changing conditions, to include plans, information, processes, requirements, and obstacles in accomplishing the mission.

### Leading People (limit 350)

Para 1.6.3.12.2. Written by the Rater. Fosters cohesive teams, effectively communicates, and uses emotional intelligence to take care of people and accomplish the mission.

- **Collaboration**: Works with others to achieve shared objectives and complete tasks or missions as a cohesive unit.
- **Emotional Intelligence**: Exercises self-awareness, manages their own emotions effectively, demonstrates an understanding of others’ emotions, and appropriately manages relationships.
- **Communication**: Articulates information in a clear and timely manner, both verbally and non-verbally, through active listening and messaging tailored to the appropriate audience.
- For a Reserve colonel in a general officer billet, say that the officer "continues in" or should "leave" the position. (Table 3.1, item 16)

### Managing Resources (limit 350)

Para 1.6.3.12.3. Written by the Rater. Manages assigned resources effectively and takes responsibility for actions/behaviors to maximize organizational performance.

- **Stewardship**: Demonstrates responsible management of assigned resources, which may include time, equipment, people, funds, and/or facilities.
- **Accountability**: Takes responsibility for the actions and behaviors of self and/or team; demonstrates reliability and transparency.

### Improving the Unit (limit 350)

Para 1.6.3.12.4. Written by the Rater. Demonstrates critical thinking and fosters innovation to find creative solutions and improve mission execution.

- **Decision Making**: Makes well-informed, effective, and timely decisions under one’s control that weigh constraints, risks, and benefits.
- **Innovation**: Thinks creatively about different ways to solve problems, implements improvements, and demonstrates calculated risk-taking.

### Mandatory comments (limit 350)

Table 3.1, item 19. Written by the Rater. Fitness for every officer. Command climate, housing and voting for the officers they apply to.

- Fitness is required on every OPB: the most recent, current score, category and exemptions. (Para 1.4.10.1)
- For a full exemption, write only the standard term, never a diagnosis or condition. (Para 1.4.10.1.2)
- Designated combat-related specialties add the combat field test (CFT) result. (Para 1.4.10.1.4)
- A commander at any point in the period needs one of the command climate sentences. The rater decides which. (Para 1.9.1)
- Oversight of military housing needs one of the housing sentences. The rater decides which. (Table 3.1, item 19)
- A voting assistance officer needs a comment on that duty. (Para 1.9.3)
- A commander, housing overseer or voting assistance officer also needs a unique performance statement on that duty. (Table 3.1, item 19)
- Fitness "Required - Not Current" or "Unsatisfactory": see the referral procedures. In the Reserve, referral is the commander's choice. (Para 1.4.10.2)
- Wording:
  - `PFA: [score]; [category]; Exemptions: [components or None]`
  - `PFA: Required - Not Current`
  - `PFA: Not Required`
  - `PFA: Medical Restriction`
  - `/ CFT: [score]; [category]; Exemptions: [components or None]`
  - `Ratee met all command climate requirements.`
  - `Ratee did not meet all command climate requirements.`
  - `The Ratee exercised effective oversight of military privatized housing.`
  - `The Ratee was not effective in oversight of military privatized housing.`

### Rater stratification (limit 45)

Table 3.1, item 14. Written by the Rater. The officer's rank among peers, if the rater gives one.

- Stratification is optional. Enter THIS SECTION NOT USED if there is none. (Para 3.15.3)
- If the rater is also the HLR, the rater's block says THE RATER IS ALSO THE HLR and any stratification goes in the HLR's block. (Table 3.1, item 14)
- Write whole numbers over the size of an authorized peer group, never a percentage. (Para 3.15.7)
- Grade comes first, then at most one more, such as "#3/7 Lt Cols, #2/5 Sq/CCs". (Para 3.15.7.2)
- For a promotion select in the Regular Air Force or Reserve, use the duty position alone, with no grade. (Para 3.15.7.3)
- A quote may come only from someone between the rater and the HLR, word for word, and replaces the evaluator's own. (Para 3.15.6.7.6)
- Add no qualifiers, such as "in first year" or "new". (Para 3.15.6.9)
- Company grade and field grade officers are not authorized peer groups. (Para 3.15.6.1)
- Do not stratify on an award. (Para 3.15.6.3)
- Second lieutenants are not stratified. (Para 3.15.6.4)
- An officer whose fitness is "Required - Not Current" or "Unsatisfactory" is not stratified. (Para 3.15.6.10)
- Wording:
  - `THIS SECTION NOT USED`
  - `THE RATER IS ALSO THE HLR`

### HLR assessment (limit 250)

Table 3.1, item 26. Written by the HLR. The higher level reviewer's overall assessment, with an assignment or developmental education recommendation if there is one.

- Only the HLR may recommend an assignment or developmental education. (Para 3.16.3)
- Name the level only (PDE, IDE or SDE), never a school. (Para 3.16.3.4.5)
- Recommend nothing beyond the next assignment. (Para 3.16.3.3)
- Make no promotion statement and no reference to a higher grade or position. (Para 3.16.1)
- Do not use "Senior" for colonel selects and below. (Para 3.16.1.3)
- Wording:
  - `THIS SECTION NOT USED`

### HLR stratification (limit 45)

Table 3.1, item 24. Written by the HLR. The officer's rank among peers, if the higher level reviewer (HLR) gives one.

- Every rule in the rater's stratification block, and:
- If the officer and the rater hold the same grade, the HLR may use the duty position alone. (Para 3.15.7.4.2)
- The HLR's peer group is no larger than the number of evaluations the HLR signs on that closeout date. (Para 3.15.7.4.1)
- Wording:
  - `THIS SECTION NOT USED`

## Every performance statement, in the four areas and the HLR assessment

- Write at least one performance statement: a standalone sentence with the officer's action and its impact, result or outcome. (Para 1.3.3.2)
- Comments fit the space provided. The AFI gives no number of characters. (Table 3.1, item 15)
- Write the OPB in myEval. AF Form 715 is only for an approved exception. (Para 1.3.3.1)
- THIS SECTION NOT USED may stand in for a performance statement. (Para 1.3.3.2)
- White space is authorized, so a short block can stay short. (Para 1.3.3.2)
- Give clear examples of both what was done and how it was done. (Para 1.6.3.12)
- Use no underline, bold, capitals or repeated exclamation marks for emphasis. (Para 1.3.4)
- Use only acronyms on the approved list: https://www.afpc.af.mil/Career-Management/Acronyms/ (Para 1.3.6.2)
- A nickname must be a form of the officer's name. Call signs and code names are not authorized. (Para 1.3.6.1)
- For a chaplain, write from a ministry-centric perspective. (Table 3.1, items 15 to 18 and 26)
- Two or three statements fit an area.
- Give each statement a subject: the officer's grade and name first, then the name or the pronoun the officer uses.
- Use each accomplishment once, in the area where it is strongest.

## Keep out of every block, except where the rule names one

- Keep every ranking in the stratification blocks, including hints such as "my #1". (Para 3.15.4)
- Keep fitness results out of every other block. Work on a unit fitness program may go in a performance area. (Para 1.4.10.1.5)
- Only the HLR may recommend an assignment or developmental education. (Para 3.16.3)
- Make no promotion statement and no reference to a higher grade or position. (Para 3.16.1)
- Do not use "Senior" for colonel selects and below. (Para 3.16.1.3)
- Schools, professional military education and advanced degrees, finished or under way. (Para 3.16.2)
- Classified information. (Para 1.12.1.1)
- Medical conditions, treatment and diagnosis. (Para 1.12.1.6)
- Marital status and family activities. (Para 1.12.2.2)
- Age, race, ethnicity, religion, sex and other personal characteristics. (Para 1.12.9)
- Anything outside the rating period, unless para 1.12.3.3 allows it. (Para 1.12.3.1)
- Comments from earlier evaluations. (Para 1.12.3.2)
- Performance feedback sessions. (Para 1.12.8)
- A medal not approved or presented in the period. Other awards may be mentioned. (Para 1.12.5)
- Separation, retirement or transfer to the Reserve. (Para 3.16.5)
- A decision to take or decline a retention bonus. (Para 3.16.4)
- Civilian jobs, unless directly related to the military position and performance. (Para 3.16.6)
- Combined Federal Campaign goals or amounts. (Para 1.12.6)

## Send the user to someone else

- Misconduct, an open investigation or a punishment: ask the staff judge advocate before writing about it. (Para 1.12.4.4.4)
- Fitness "Required - Not Current" or "Unsatisfactory": see the referral procedures. In the Reserve, referral is the commander's choice. (Para 1.4.10.2)
- If the last evaluator is not an Air Force member or civilian, an Air Force advisor is needed. (Para 1.6.7.4.1)

## Output

Plain text in this form, one statement to a line in the four areas, with no markdown. The worksheet opens it as it is.

```
SORTING
<each fact: area, block, or LEFT OUT and why>

DUTY DESCRIPTION (limit 450)

<text>

EXECUTING THE MISSION (limit 350)

<text>

LEADING PEOPLE (limit 350)

<text>

MANAGING RESOURCES (limit 350)

<text>

IMPROVING THE UNIT (limit 350)

<text>

MANDATORY COMMENTS (limit 350)

<text>

RATER STRATIFICATION (limit 45)

<text>

HLR ASSESSMENT (limit 250)

<text>

HLR STRATIFICATION (limit 45)

<text>

STILL NEEDED
<list>
```

## Fill in opb-worksheet.xlsx, only if you can edit files

The empty worksheet is at https://dadatuputi.github.io/usaf-officer-performance-brief/opb-worksheet.xlsx. Write only these cells; formulas do the rest. "Statement 1 first" is TRUE, or FALSE to put statement 2 first.

- Duty description: Text F17
- Executing the Mission: Statement 1 F17, Statement 2 F39, Statement 1 first G59
- Leading People: Statement 1 F17, Statement 2 F39, Statement 1 first G59
- Managing Resources: Statement 1 F17, Statement 2 F37, Statement 1 first G55
- Improving the Unit: Statement 1 F17, Statement 2 F37, Statement 1 first G55
- Mandatory comments: Text F17
- Rater stratification: Text F15
- HLR assessment: Text F17
- HLR stratification: Text F17
- Notes: Notes F7
