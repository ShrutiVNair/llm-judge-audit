# Brief: fix <kind of findings> in <scope> (working copies, no git)

## Access
- Run every command on `<machine>` through the existing connection: `<command prefix>`.
- Multi-line scripts: write a local file and send it over stdin.
- The machine is shared. Do NOT run container builds, benchmark runs or other heavy jobs. Only light checks are allowed:
  `python3 -m py_compile`, `bash -n`, small unit runs of a changed helper.

## Where things are
- Folders you edit: `<workspace>/<working-copy>/<item>/`
- Pristine copies, for reference and diffs: `<workspace>/<pristine-copy>/<item>/`. Never edit these.
- Previous analysis per item: `<path>/<item>/<report>.json` (fields: id, severity, dimension, title, detail, evidence, fix).

## Hard rules
- Edit only inside your assigned items' folders.
- Never run `git commit / push / checkout / reset / stash` in those clones.
- Never read or print `<workspace>/.env` or any token.
- Do not touch the analysis tool itself. These issues are already fixed there, so skip them: <list>.

## What to do per item
1. Read the analysis. List every blocker and major finding, plus minors that point at a concrete defect.
2. For each finding, read the actual files and decide:
   - Real defect: fix it.
   - Refuted or false positive: do not change anything; record why.
   Verify every claim yourself. Findings can be wrong.
3. Fix properly and minimally, in the item's own style. Keep the instruction, the docs and the verifier consistent with each other.
   Do not change difficulty or scoring unless a finding requires it. If the reference result could change, say so.
4. Material shared with the agent on purpose: check whether it really reaches the agent's image.
   - A real leak: fix it.
   - Intentional: declare it in the item's metadata with a reason that can be checked from the build files.
5. Write `<workspace>/fixes/<item>.md`. For each finding id, write one of:
   - FIXED: files changed, and one line on what changed.
   - NOT CHANGED: why.
   End with: `Needs oracle re-run: yes/no` and `Scoring changed: yes/no`.
6. Syntax-check every file you changed.

## Report back (short)
Per item:
- findings fixed and findings left;
- files changed;
- whether the oracle needs a re-run;
- any risk you are unsure about.

---
## Round <n> addendum (<date>): overrides the above where they differ
- <New input location, narrower scope, new rules.>
- Append a `## Round <n>` section to each fix log. Do not rewrite earlier rounds.
