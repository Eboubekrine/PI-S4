# Assumptions and Limitations

## MNSLK Priority Rule Ambiguity
The repository defines 11 priority rules for the MSRCPSP scheduling pipeline. However, the rule **MNSLK (Minimum Network Slack)** has no canonical formula distinct from **MSLF (Minimum Slack First)** in the provided documents and solver base code. Both rules calculate activity priority using the standard slack formula (`latest_start - earliest_start`). 

Without an explicitly proven alternative formula provided by the project references, inventing a new formula would compromise the scientific integrity of the experiments. Thus, MNSLK is explicitly marked as **unresolved**. 

To maintain functionality and experiment reproducibility, the solver treats MNSLK identically to MSLF, but any scientific conclusion drawn regarding MNSLK's individual performance should be interpreted with this limitation until the project team formally defines its canonical difference.

## Strict Validation Constraints
The original solver implementation featured a progressive relaxation strategy (e.g., ignoring skill level requirements if no suitable resource was found) to prevent scheduling deadlocks. For scientific dataset generation, this relaxation logic was deemed a threat to dataset integrity. The system now enforces a strict mode where missing skills or insufficient levels will lead to a failed schedule (`makespan = null`). This is a necessary limitation to avoid corrupting the machine learning pipeline with suboptimal or invalid data.
