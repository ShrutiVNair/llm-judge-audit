# Agent-executable SOPs: handing work to coding agents on shared infrastructure

During the audit, most of the hands-on work was done by coding agents (Claude Code), not by me: running the judge on a remote server, fixing task files, re-running gates. Each agent session started from a written brief. The briefs went through several rounds. This page describes the pattern they ended up with, so it can be reused for any long-running agent job on a machine other people also use.

Two templates go with it:

- [templates/handoff-template.md](templates/handoff-template.md) is for handing a whole job to a new agent session. Use it when a session runs out of context, a limit is hit, or the job moves to another person.
- [templates/fix-brief-template.md](templates/fix-brief-template.md) is for sending one well-scoped piece of work (for example "fix these findings in these tasks") to one or more agents in parallel.

## The rules

### 1. Scoped folders

Name the exact folders the agent may write to, and say that everything else is read-only.

- Keep a **pristine copy** next to the working copy, and never edit it. Diffs come from comparing the two, so there is always a clean before and after.
- Give each parallel agent **its own task folders**, so two agents never edit the same file.
- On a shared machine, ban heavy or global actions outright: no container builds, no cache clean-up, no deleting outside the workspace without asking. Allow only light checks (syntax checks, small unit runs).

### 2. No commits

The agent does not run `git commit`, `push`, `checkout`, `reset`, `stash` or sparse-checkout changes in any clone. Fixes stay as files in the working copy. A person reviews the diff and decides what goes upstream. This keeps the repositories' history clean, and nothing the agent did becomes permanent until someone reviews it.

### 3. No credential reads

- The token lives in one file (`.env`, `chmod 600`) on the machine that needs it. Nothing reads or prints it: not the agent, not the scripts, not the logs.
- A person sets the token up, or rotates it, with a hidden prompt. It never goes in chat, a command line, a brief or a log.
- If a server's own login lacks access, fetch the files on another machine and copy them over. Do not borrow someone else's credentials on the server.
- Never write passwords or tokens into the handoff itself. Write "password from the owner".

### 4. Spend gate before the expensive step

- **Probe first:** run one unit and read its cost before running all of them.
- **Hard cap in the runner:** no new unit starts once logged spend reaches the cap.
- **Stop flag on auth and limit errors:** the first "spend limit" or "failed to authenticate" stops the batch, instead of letting every remaining task fail the same way.
- **Ask before the next tier:** anything above the approved budget, or a larger scope, needs the owner's yes first. The brief states the approved figure and the spend so far, so the agent can tell when it is close.
- **Resumable by design:** finished work is cached, so stopping costs nothing and restarting is one command.

### 5. Long jobs survive disconnects

Run long jobs inside `tmux` on the server, not as background jobs of the agent session. Reuse one SSH control connection. Send multi-line scripts over stdin instead of inline-escaped strings, which break.

### 6. Findings can be wrong; verify before fixing

The brief tells the agent to check each finding against the actual files before changing anything. For each finding the agent records **FIXED** (which files, one line on what changed) or **NOT CHANGED** (why). It does not silently skip findings, and it does not fix things that are not broken.

### 7. Say what needs re-checking

Every fix report ends with two lines: **Needs oracle re-run: yes/no** and **Scoring changed: yes/no**. Anything that touches grading triggers the gates again. This makes the cost of a change visible to the person reviewing it.

### 8. The handoff states the current state, not the history

A handoff answers:

- What is the goal?
- What are the hard rules?
- How do I get access?
- What is the state of each item right now? (a table)
- What exactly are the next steps? (commands that can be copied)
- What are the known problems and their fixes?
- What has been spent?

History stays in logs. When something changes in a later round, add a dated **addendum that overrides earlier text where they differ**. Do not rewrite the brief, because agents already working from it need to see what changed.

### 9. Known problems table

Each time something breaks, add a row: symptom, then fix. Examples:

- Spend limit hit: stop, ask for the limit to be raised, re-run.
- Input too large for the model: skip files over a size cap and record that.
- A sandbox variable redirecting API calls: unset it in the runner.

The next session then does not lose an hour to the same error.

## Why it works

An agent will follow a clear contract closely and fill a vague one with guesses. Scoped write access, no commits and no credential reads limit the damage of a wrong guess. The spend gate limits its cost. The FIXED / NOT CHANGED log and the gate re-runs let a person review a day of agent work in minutes.
