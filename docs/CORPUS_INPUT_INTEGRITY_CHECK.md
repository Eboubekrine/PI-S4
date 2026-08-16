# Corpus Input Integrity Check

## File

- Path: `Instances/MSLIB_Set1_1.msrcp`
- Branch context: `fix/msrcpsp-skill-level-feasibility`

## Textual Diff Result

- `git diff -- Instances/MSLIB_Set1_1.msrcp` shows one changed line in the
  Workforce Module with Skill Levels.
- The only visible change is trailing spaces after:
  `3	2	1	4`
- `git diff --ignore-space-at-eol -- Instances/MSLIB_Set1_1.msrcp` produced no
  diff.
- `git diff --check -- Instances/MSLIB_Set1_1.msrcp` reported:
  `Instances/MSLIB_Set1_1.msrcp:49: trailing whitespace.`

Conclusion: the working-tree change is whitespace-only at end of line.

## Parser Equivalence

The HEAD version and the working-tree version were parsed with
`MSRCPSPParser.parse_file` from `msrcpsp_final.py`. The parsed project payloads
were normalized to JSON and hashed.

- HEAD parsed hash:
  `ff6f493b534d0604779e9d790ecdd8e28ca1bcbeb4d5d350d9c3ea08fd914a33`
- Working-tree parsed hash:
  `ff6f493b534d0604779e9d790ecdd8e28ca1bcbeb4d5d350d9c3ea08fd914a33`
- Parser output identical: yes

## Parsed Counts

Both HEAD and working-tree versions produced identical parsed values:

- Activities: 32
- Resources: 4
- Skills: 4
- Levels: 5
- Base deadline: 133
- Level deadline: 130
- Precedence edges: 76
- Total duration: 171
- Total skill requirements: 79
- Total skill-level entries: 79
- Resource skill entries: 16
- Resource level entries: 43

Task count, resource count, skill requirements, precedences, deadlines,
resource capabilities, skill levels, and all parsed activity/resource values are
identical.

## Recommendation

Preserve and temporarily isolate the whitespace-only patch outside the canonical
experiment, then restore `Instances/MSLIB_Set1_1.msrcp` to `HEAD` before
canonical strict dataset generation. This avoids silently altering the
scientific input corpus while keeping the user's pre-existing modification
recoverable.
