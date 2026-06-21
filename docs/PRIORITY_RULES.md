# Priority Rules

The MSRCPSP solver implements the following 11 priority rules for activity scheduling:

1. **EST (Earliest Start Time):** Activities are sorted by their minimum possible start time, ascending.
2. **LFT (Latest Finish Time):** Activities are sorted by their latest possible finish time, ascending.
3. **MSLF (Minimum Slack First):** Activities are sorted by their slack (`latest_start - earliest_start`), ascending.
4. **MNSLK (Minimum Network Slack):** *Unresolved / Ambiguous.* Currently mimics MSLF due to missing canonical definition in the codebase. Requires configuration-driven selection or team clarification.
5. **SPT (Shortest Processing Time):** Activities are sorted by their duration, ascending.
6. **LPT (Longest Processing Time):** Activities are sorted by their duration, descending.
7. **FCFS (First Come First Serve):** Activities are sorted by their original instance ID, ascending.
8. **LST (Latest Start Time):** Activities are sorted by their latest start time, ascending.
9. **GRPW (Greatest Rank Positional Weight):** Activities are sorted descending by the sum of their duration and the total duration of all their successors (direct and indirect).
10. **GRPW* (Modified GRPW):** Activities are sorted descending by `GRPW * (1 + cumulative scarcity of required skills)`.
11. **MIS (Most Immediate Successors):** Activities are sorted by the number of their direct successors, descending.

*Note: All priority rules now use deterministic tie-breaking by falling back to the activity ID if primary metrics are equal.*
