# DBE development workflow

- Develop on dev/v237 or a subsequent version branch, never directly on main.
- Review changes and run regression tests before requesting release approval.
- Verify Safari startup, multi-season progression and existing save compatibility for gameplay releases.
- Update service worker cache version when distribution assets change.
- Open a draft pull request for review; merge only after explicit release approval.
- Verify GitHub Pages deployment and published version after merge.

This document is also a non-runtime write-access verification. It does not change gameplay or save data.

## Continuous code quality
- Simplify unnecessary branches and dependencies; consolidate duplicated logic.
- Add regression tests for existing behavior, including save compatibility.
- Derive team counts and configuration from canonical state rather than hardcoded UI constants.
- Profile performance before optimization; avoid speculative abstractions.
- Batch implementation, tests and review into meaningful milestones; defer nonblocking improvements to backlog.
