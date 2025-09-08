# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Directives for Claude

**Code Quality Checks (MANDATORY after any code changes):**

1. **Lint Check**: Run `uv run ruff check .` and fix all issues with `uv run ruff check . --fix`
   * DO NOT lint check files under `.venv`

2. **Test Validation**: Run `uv run pytest` to ensure all tests pass

3. **Dead Code Detection**: Run `uv run vulture .` and ask if flagged dead code should be removed

4. **Whitespace Cleanup**: Run `find . -name "*.py" -not -path "./.venv/*" -exec sed -i 's/[[:space:]]*$//' {} \;` to remove trailing whitespaces
   * Verify with: `find . -name "*.py" -not -path "./.venv/*" -exec grep -Hn '[[:space:]]$' {} \;` (should return nothing)

5. **Tab Replacement**: Run `find . -name "*.py" -not -path "./.venv/*" -exec sed -i 's/\t/    /g' {} \;` to replace tabs with 4 spaces

6. **Newline Check**: Ensure all files end with a newline character

**Execute these checks in the exact order listed above before considering any code task complete.**
