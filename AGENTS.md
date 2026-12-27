# AGENTS.md — ticketing-platform

This is the Engineering Mastery learning capstone. Read [AI_WORKFLOW.md](AI_WORKFLOW.md),
[architecture v0](docs/architecture-v0.md), and the system invariants in
[CLAUDE.md](CLAUDE.md) before implementation.

## Learning boundaries

- The [Engineering Mastery Hub](https://app.notion.com/p/3bd82d97bcf5813fa0adfa1a529925a0)
  owns the sequential Day queue, Critical debt, active Day, latest sitting and
  Finish When. Review those before beginning a learning session.
- In the D006–D010 controlled trial, teach unfamiliar mechanisms first and wait
  for the learner’s own prediction and specification. Reserve focused manual
  practice for unfamiliar, foundational, or weak skills. Keep answers back
  during unaided checks.
- Implement only an approved, bounded brief with learner-owned invariants,
  failure cases and acceptance checks. Leave reserved exercises to the learner.
  Report changes, actual test results, and what still needs verification. The
  learner reviews, tests, exercises failure, debugs, measures where relevant,
  and explains decisions unaided. Agent output alone is insufficient for mastery.
- Advance curriculum progress only when the original Finish When and evidence
  requirements are met. Use the Hub’s D010 review before applying post-trial changes.

## Repository safeguards

- Work on a branch with local or test values. Never use production credentials,
  push to `main`, or deploy. Follow the command approvals in AI_WORKFLOW.md.
- Ask before modifying or deleting existing acceptance tests. Preserve unrelated
  work. Get the learner’s explicit approval before creating a commit or merging.
- Use high reasoning effort for complex concurrency, security review, or major
  design decisions and medium for routine work where the client offers it. Keep
  file and network access scoped to the task and use approved local test environments.
- The learner is the only git author and committer. Never name an AI tool in commit
  messages, authors, co-author lines, branch names or PR text.
