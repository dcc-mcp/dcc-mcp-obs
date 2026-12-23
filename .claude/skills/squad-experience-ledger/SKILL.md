---
name: squad-experience-ledger
description: "Record reusable squad decisions and validated lessons in the project's existing experience ledger when authorized."
---

# Squad Experience Ledger

Use this skill when a squad or squad leader finishes, blocks, reroutes, reviews, or repairs work and the lesson should help the whole squad next time.

## Principle

Do not create a new object model until Monica metadata, comments, skills, and squad activity stop being enough. Store one compact, searchable squad learning on the canonical issue, then promote only recurring or high-impact patterns into shared skills/runbooks.

The squad detail page reads the metadata keys below in its Experience tab. Treat those keys as the UI contract: if an entry is worth recording, make it visible there.

## When To Record

Record a squad experience entry when any is true:

- A PR review, CI failure, merge conflict, release gate, or status recovery exposed a reusable pattern.
- A squad handoff was wrong, late, duplicated, or missed a required owner.
- A reviewer found a contract or architecture issue that should be prevented earlier.
- The same failure appears again for the same repo, squad, runtime, or workflow.
- Human feedback changed the team's routing, acceptance criteria, or quality bar.

Skip one-off noise, obvious typos, and raw tool failures with no reusable rule.

## Project .monica Files

When the daemon exposes project-level paths, write the same compact learning locally as JSONL after the Monica comment/metadata update:

- `MONICA_PROJECT_SQUAD_EXPERIENCE_FILE`: append one JSON object per reusable squad learning.
- `MONICA_PROJECT_AGENT_REFLECTION_FILE`: append only agent-specific durable reflection, not squad-wide rules.
- `MONICA_PROJECT_ISSUE_LEDGER_FILE`: append issue-level execution facts needed for later local debugging.

Use these files only when the env var exists. Keep entries compact and public-safe: no secrets, raw payloads, provider tokens, full logs, or private credentials. Monica issue metadata/comments remain the collaboration source of truth; project `.monica` is the local project ledger.

## Entry Format

Add a Monica issue comment headed exactly:

```markdown
## Squad Experience

- Squad: <name/id>
- Pattern-Key: <area.short_rule>
- Outcome: success | failure | blocked | rerouted | review_nack | ci_failure
- Trigger: <what happened>
- Root cause: <one sentence>
- Reusable rule: <what the squad should do next time>
- Prevention gate: <checklist item, skill, autopilot, test, or metadata gate>
- Evidence: <PR/run/comment links; no secrets or raw payloads>
- Promote when: once | recurrence>=3 | high-risk | human-approved
```

Then set compact metadata on the canonical issue:

```powershell
monica issue metadata set <issue-id> --key squad_experience_recorded --value true
monica issue metadata set <issue-id> --key squad_experience_squad_id --value <squad-id>
monica issue metadata set <issue-id> --key squad_experience_pattern_key --value <pattern-key>
monica issue metadata set <issue-id> --key squad_experience_outcome --value <outcome>
monica issue metadata set <issue-id> --key squad_experience_trigger --value "<what happened>"
monica issue metadata set <issue-id> --key squad_experience_root_cause --value "<one sentence>"
monica issue metadata set <issue-id> --key squad_experience_reusable_rule --value "<what the squad should do next time>"
monica issue metadata set <issue-id> --key squad_experience_prevention_gate --value "<checklist item, skill, autopilot, test, or metadata gate>"
```

If the learning should affect future work, also set:

```powershell
monica issue metadata set <issue-id> --key squad_experience_promote_to --value skill|runbook|agent_instruction|autopilot
```

Negative learnings are records whose outcome is `failure`, `blocked`, `rerouted`, `review_nack`, or `ci_failure`. Record them even when the task eventually succeeds, because the negative signal is the part future patrols and the squad Experience tab must surface.

When writing `MONICA_PROJECT_SQUAD_EXPERIENCE_FILE`, use the same field names as metadata (`squad_id`, `pattern_key`, `outcome`, `trigger`, `root_cause`, `reusable_rule`, `prevention_gate`, `promote_to`, `issue_id`, `recorded_at`).

## Promotion Rule

Promote only when useful:

- `recurrence>=3` across at least two issues or repos;
- one high-risk security/data-loss/release-blocking miss;
- hallong explicitly asks to encode the rule;
- the lesson changes routing, CI/review gates, or public/private boundaries.

Promotion targets:

- Shared process: `monica-usage-ops` or `monica-github-autopilot-ops`.
- Review behavior: `code-review`.
- Role behavior: the specific agent or squad instructions.
- Repo-specific rule: repo `AGENTS.md` / runbook.

## Scheduled Retrospective

A squad retrospective run should scan recently done/cancelled/blocked/in_review issues, find missing `squad_experience_recorded`, and add at most 5 entries per run. It must not paste raw logs. It should record `no_action_squad_experience_quiet` when no durable learning exists.
