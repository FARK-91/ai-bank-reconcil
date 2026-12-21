---
name: code-review
description: Reviews recent changes in a clean context against the active story, acceptance criteria, and project rules. Reports blockers and suggestions without modifying files or committing.
disable-model-invocation: true
---

# Code Review

Review the recent changes in a clean context against the active story and project rules. Do not modify files or commit.

## 1. Context

- Read `AGENTS.md` and the active story (e.g., `story/story-XX.md`).
- Inspect the changed/new files and `git diff` (if available).

## 2. Checklist

Check and report only real, actionable findings:

1. **Acceptance criteria:** every criterion of the story is covered; nothing out of scope was added.
2. **Correctness & edge cases:** empty inputs, error boundaries, data types, signs, and contracts between adapters and services.
3. **Tests:** tests verify behavior through the public interface, expected values come from requirements (not duplicated logic), and all tests pass.
4. **Simplicity:** no dead code, unnecessary abstractions, or duplicated logic.
5. **Security & config:** no hardcoded credentials, secrets, or unsafe parsing.

## 3. Output

Present a concise report grouped by severity:

- **Blocker:** bugs, missing criteria, broken tests, or security issues.
- **Suggestion:** concrete improvements worth considering (optional).
- **Looks good:** brief confirmation of what passes cleanly.

Finish with a clear recommendation: **Ready to commit** or **Fix blockers first**. Never apply fixes or commit automatically.
