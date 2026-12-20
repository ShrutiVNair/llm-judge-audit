# Handoff: <job name> (<date>, <time and zone>)

Paste this whole file into a new agent session as the first message.

## Goal
<One paragraph: what done looks like, and where the deliverable goes.>

## Hard rules
- Never read, print, log or commit the token. It lives only in `<workspace>/.env` (chmod 600) on `<machine>`.
- No `git commit / push / checkout / reset / stash` in any repository. Read-only analysis plus edits to working copies.
- Edit only `<workspace>/<working-copy>/<scope>/`. Never touch `<workspace>/<pristine-copy>/`.
- The machine is shared: no heavy builds or cache clean-up, and nothing deleted outside `<workspace>` without asking the owner.
- Spend: approved up to <amount>. Ask the owner before going above it or starting <next scope>.

## Access
- Machine: `<user>@<host>` (password from the owner, not written here).
- Connection: open one control connection, then reuse it for every command.
- Workspace: `<workspace>`. Long jobs run in tmux sessions (`tmux ls`).
- Send multi-line scripts over stdin: `ssh ... 'python3 -' < script.py`.

## Rotating credentials (if a limit is hit)
1. The owner runs the token set-up with a hidden prompt; the new token goes straight into `.env`.
2. Test the token before replacing the old one, and keep the old one as `.env.prev`.
3. Clear the stop flag the limit left behind: `rm -f <workspace>/logs/STOP`.

## State right now
| Item | Check status | Latest analysis | Note |
|---|---|---|---|
| <item> | pass / running / failed | <verdict> (round <n>) | <one line> |

## Next steps
1. <Exact command, and what to look for in its output.>
2. <...>
3. Report: <which summary scripts to run, which tables to produce, and where to put them>. Say clearly what is unpushed.

## Known problems and fixes
| Symptom | Fix |
|---|---|
| spend limit in a log | stop; owner raises the limit; re-run (finished work is cached) |
| input too large for the model | skip files over <size>; re-run that stage |
| background jobs die when the session ends | run inside tmux on the server |

## Known limitations (say so in the report)
- <Things that are not fixable cheaply, and why.>

## Spend so far
- <Stage>: <amount>.
- Remaining estimate: <amount>. Total vs approved: <amount> / <amount>.

---
## Addendum <date> (overrides the above where they differ)
- <What changed and what to do differently.>
