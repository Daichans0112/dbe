# Engineering operating model

Product owner and architect decide product goals, major mechanics, scope and tradeoffs. Routine implementation, refactoring, regression tests and defect fixes do not require separate approval.

- Implementer: deliver cohesive changes, reuse shared engine, maintain save compatibility and backlog.
- Reviewer: inspect actual diff for regression, duplication, hardcoded configuration, performance and unintended gameplay consequences; add reproducible tests.
- CI: execute syntax and career regression checks on each development push; extend tests for changed behavior.
- Release manager: require successful CI for exact revision before LAB publication; production merge requires explicit approval. Record remaining limitations.

Roles are responsibilities, not claims that independent agents are currently running. Delegate to available coding agents when execution and permissions support it. Never claim unattended execution without a real scheduled task or job.

Report meaningful milestones, test evidence, blockers and decisions requiring product-owner input; avoid stopping after routine source inspection.
