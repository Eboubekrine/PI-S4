# Skill-Level Worker-Slot Mapping Fix

## Verified representation

`MSRCPSPParser` reads `Skill Requirements Module` rows into
`Activity.skill_requirements`, one worker count per skill. It reads the
corresponding `Skill Level Requirements Module` row into
`Activity.skill_level_requirements`. The instance files show that the latter is
a flattened worker-slot list, not a skill-indexed list. A `-1` row is parsed as
an empty list and is used by zero-worker dummy activities.

Resource data has a different shape: `Resource.skills[skill_index]` states
whether a resource possesses a skill and
`Resource.skill_levels[skill_index]` gives that resource's level for the skill.

## Cumulative-offset mapping

For skill `s`, its levels occupy the half-open slice

```text
offset = sum(skill_requirements[:s])
levels = skill_level_requirements[offset:offset + skill_requirements[s]]
```

Each element in that slice becomes one worker slot. For example,
`[2, 0, 3]` and `[1, 2, 3, 1, 2]` map to skill 0 levels `[1, 2]`, no skill 1
slots, and skill 2 levels `[3, 1, 2]`. The required invariant is
`len(skill_level_requirements) == sum(skill_requirements)`; no padding,
truncation, default level, or guessed mapping is permitted.

## Assignment and feasibility

Strict assignment builds eligible resources for every expanded slot. A
resource is eligible only when it possesses the slot's skill, meets its minimum
level, and is free for the activity interval. A deterministic bipartite
matching assigns a distinct resource to every slot. Failure to obtain a full
matching leaves the activity unscheduled and produces a structured scheduler
failure.

Static feasibility uses the same slot expansion and matching without temporal
availability. It proves only that each activity can be staffed in isolation.
It does not sum demand across activities and therefore does not claim temporal
or project-wide infeasibility from aggregate worker counts.

The validator consumes assignments in canonical slot order and checks exact
cardinality, distinct resource IDs, skill possession, slot-specific level,
resource overlap, precedence, completeness, duration, and makespan.

## Evidence and uncertainty

Verified from code and files:

- parser field shapes and the `-1` conversion;
- worker-slot list lengths and ordering in the inspected MSLIB files;
- resource skill and level arrays are skill-indexed;
- the former scheduler and validator incorrectly indexed slot levels by skill.

Uncertain:

- the repository contains no authoritative external `.msrcp` format
  specification, so ordering is established from the parser and supplied
  corpus rather than a cited upstream standard;
- no non-dummy activity is intentionally allowed to omit its level row. Under
  strict scientific processing, such a row is classified as invalid input.
