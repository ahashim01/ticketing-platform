# AI Workflow Agreement — ticketing-platform

_Agreed at D003 (2026-11-21). Reviewed at every Weekly Review._

The [Engineering Mastery Hub](https://app.notion.com/p/3bd82d97bcf5813fa0adfa1a529925a0) owns the Day queue, objectives, Finish When, and mastery evidence. This repository agreement applies the Hub’s D006–D010 controlled trial.

How AI agents (Claude Code etc.) work in this repo, and what I keep for myself.
I own every line that gets merged, whoever typed it.

---

## 1. AI-Native Mastery Learning trial

- **Deep Mastery.** Learn the mechanism and work through an example. I predict behavior
  and specify requirements, invariants, failure cases, and acceptance checks before
  implementation. I do a small manual exercise when a mechanism is unfamiliar,
  foundational, or still weak. Give hints and wait for my reasoning.
- **AI-Native Delivery.** Once I can defend the mechanism and approve the brief,
  agents may implement routine scoped work such as scaffolding, fixtures, seed data,
  or test plumbing. I own architecture, data and security boundaries, the acceptance
  tests, and final decisions. I review, test, exercise failures, debug, and measure
  where relevant.
- **Independent Verification.** Hold back answers, hints, and agent output during
  selected unaided explanations, review, and debugging checks. Record what I verified.
  Apply the original Finish When and follow the Hub’s Day order. At D010, compare
  actual sittings for comparable outcomes, delayed recall, review and debugging
  independence, and test and measurement quality before changing estimates.

Outside the trial, follow the mode and scope in the Hub for the active Day.

## 2. My tests are the spec

1. I write or explicitly approve the tests that define correctness before the agent
   implements the change. Capture the expected failing baseline where applicable.
   A separate failing-test commit is optional and requires my explicit approval.
2. The agent writes the implementation against those checks and reports the actual
   commands, results, and gaps.
3. The agent may add tests. It must get my approval before changing or deleting my
   tests. I review every change to my acceptance tests line by line.

## 3. Every delegation uses this brief

```
Goal:          Day, desired behavior, and the learner’s prediction
Constraints:   stack, guarantees, invariants, and failure cases
In scope:      bounded work, allowed files, and permitted commands
Out of scope:  reserved manual practice and excluded changes
Acceptance:    exact test commands, expected outcomes, and measurement plan
Approval:      learner approval of the brief and acceptance checks
```

- One task = one branch.
- Keep diffs reviewable: about 300 changed lines max. Bigger → split the task.

## 4. Context lives in files, not in chat

- Root `AGENTS.md` and `CLAUDE.md` point agents to `docs/architecture-v0.md` and this file.
- System invariants are written down once (in `CLAUDE.md`) and every agent works
  against them. They are the same invariants I am tested on.

## 5. Sandbox and permissions

- Agents work on **branches only**. They never push to `main` and never deploy.
- Get the learner’s explicit approval before creating any commit or merging.
- **No production credentials** and no `.env` with real secrets. Only local/test values.
- Pre-approved commands: running tests, lint and formatting only.
- Everything else needs my approval: installing packages, running migrations, network
  access, deleting files.

## 6. Validation before merge

### Automated (CI + pre-commit), so I never check these by hand
- Lint and formatting
- Unit and integration tests
- Secret scanning (no hard-coded secrets)

### Human checklist (what CI can't see)
1. I have read and understood every line. If I can't explain it, it doesn't merge.
2. **Concurrency:** what happens with two buyers and one seat? Is there a test for it?
3. **Failure paths:** retries, timeouts, partial failure. Is the invariant still safe?
4. **Authorization:** can user A act on user B's reservation or order?
5. **Migrations:** reversible, and safe to run against live data?
6. **Observability and performance:** logs and metrics cover the risky path. When required, use comparable workloads and capture baseline and result.
7. Follows the project's conventions.

**Merge rule:** agent-written code merges only after CI is green **and** every item above
is checked.

## 7. What stays human-only

- **Deploying and pushing to `main`.** Nothing ships without my review, my quality check
  and my explicit approval.

## 8. Record what I validated

Every agent PR description ends with one line:

```
Validated: <what I checked> — <how> (e.g. "concurrency: ran 200 parallel reserve calls, 0 oversold")
```

For portfolio evidence, record the learner’s specification, delegated scope,
unaided explanation or diagnosis, one review finding or fault checked, and the
verified test or measurement with workload, result, and artifact link. Distinguish
agent-reported results from checks I performed.

---

## Open challenge (revisit at D005 Weekly Review)

- Deployment approval is an operational gate. Should correctness decisions also be
  human-only: seat-state invariants, data ownership, transaction boundaries?
