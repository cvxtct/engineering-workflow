---
name: ew-review
description: Review an engineering change against acceptance criteria and verification evidence. Use when asked for a read-only review or to assess readiness for merge.
---

Read the original request and project instructions before the implementation summary.
Identify expected behavior, likely failure cases and non-goals. Inspect the complete
diff, relevant callers and tests. Distinguish introduced defects from existing ones.

For each material finding report severity, file and line, trigger, impact and
a focused correction. State which criteria have direct evidence and what remains
unverified. If no defects are found, report that plainly with any coverage gaps.
Stay read-only. Do not publish comments, approve or merge.
