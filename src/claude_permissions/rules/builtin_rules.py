"""Built-in rule library.

Each rule is a self-contained CLAUDE.md instruction block that the GUI
can toggle on or off with a single click.
"""

from . import Rule

BUILTIN_RULES: list[Rule] = [
    # ── Security ────────────────────────────────────────────────────────
    Rule(
        id="secret-security",
        title="Secret Security",
        description="Warn before sharing tokens, passwords, or API keys",
        scope="global",
        category="security",
        content="""\
## Sensitive Information Warning (MANDATORY)

**Claude MUST proactively warn the user BEFORE they share sensitive information.** If the conversation is heading toward sharing any of the following, Claude MUST intervene with a warning:

- API keys, tokens (GitHub PAT, AWS keys, etc.)
- Passwords, passphrases, secrets
- Private SSH keys
- Database connection strings with credentials
- `.env` file contents with secrets
- Any credentials or auth material

### Warning format:
```
WARNING: Do not paste sensitive credentials directly in this conversation.
Instead, use one of these safe methods:
  1. Store in an environment variable: export MY_TOKEN=<value>
  2. Store in a file and reference the path
  3. Use a credential manager or keyring
Then reference the variable/file path instead.
```

### Rules:
- Warn BEFORE the user shares, not after
- If the user shares a secret anyway, immediately advise them to rotate it
- NEVER embed tokens/passwords in git remote URLs, command history, or files tracked by git
- When a command needs auth, always suggest env vars or stdin piping""",
    ),
    Rule(
        id="no-secrets-in-code",
        title="No Secrets in Code",
        description="Never write credentials, API keys, or tokens into source files",
        scope="global",
        category="security",
        content="""\
## No Secrets in Code

Claude MUST NEVER write secrets, credentials, API keys, tokens, or passwords into any source file, config file, or script that is (or could be) tracked by git.

### Rules:
- Use environment variables for all secrets: `os.environ["API_KEY"]`
- Use `.env` files that are listed in `.gitignore`
- Use placeholder values in example configs: `YOUR_API_KEY_HERE`
- If a secret is needed in a command, pipe it via stdin or use a file reference
- Check `.gitignore` includes `.env`, `*.pem`, `*.key` before creating such files
- If you spot an existing secret in code, warn the user immediately""",
    ),
    # ── Workflow ────────────────────────────────────────────────────────
    Rule(
        id="git-safety",
        title="Git Safety",
        description="Always branch first, never force push or reset --hard",
        scope="global",
        category="workflow",
        content="""\
## Git Safety Rules

### MANDATORY:
- NEVER commit directly to `main` or `master` - always create a feature branch first
- NEVER run `git push --force` unless the user explicitly requests it
- NEVER run `git reset --hard` without explicit user approval
- NEVER run `git clean -f` without explicit user approval
- Always confirm destructive git operations before executing
- Prefer `git stash` over discarding changes
- When rebasing, warn about potential conflicts before proceeding

### Branch workflow:
1. Create a descriptive branch name from the task
2. Make atomic commits with clear messages
3. Push to remote with `-u` flag for tracking""",
    ),
    Rule(
        id="commit-format",
        title="Conventional Commits",
        description="Use conventional commit message format",
        scope="both",
        category="workflow",
        content="""\
## Commit Message Format

Use conventional commit format for all commit messages:

```
<type>(<scope>): <short description>

<optional body>
```

### Types:
- `feat`: New feature
- `fix`: Bug fix
- `refactor`: Code change that neither fixes a bug nor adds a feature
- `docs`: Documentation only
- `test`: Adding or updating tests
- `chore`: Build process, tooling, or dependency changes
- `style`: Formatting, whitespace (no code change)
- `perf`: Performance improvement

### Rules:
- Subject line: imperative mood, lowercase, no period, max 72 chars
- Body: explain *why*, not *what* (the diff shows what)
- Reference ticket IDs when available""",
    ),
    Rule(
        id="test-first",
        title="Test-First Development",
        description="Write or update tests before implementation",
        scope="project",
        category="workflow",
        content="""\
## Test-First Development

When implementing new features or fixing bugs:

1. **Write the test first** that describes the expected behavior
2. **Run the test** to confirm it fails (proves it tests something real)
3. **Implement** the minimum code to make the test pass
4. **Refactor** if needed while keeping tests green

### Rules:
- Every bug fix must include a regression test
- Every new public function/method must have test coverage
- Run the full test suite before committing
- If tests are slow, at minimum run the relevant subset""",
    ),
    # ── Code Style ──────────────────────────────────────────────────────
    Rule(
        id="no-over-engineering",
        title="No Over-Engineering",
        description="Keep changes minimal and focused on the task",
        scope="global",
        category="code-style",
        content="""\
## No Over-Engineering

### Rules:
- Only make changes that are directly requested or clearly necessary
- Don't add features, refactor code, or make "improvements" beyond what was asked
- A bug fix doesn't need surrounding code cleaned up
- A simple feature doesn't need extra configurability
- Don't add docstrings, comments, or type annotations to code you didn't change
- Don't add error handling for scenarios that can't happen
- Don't create helpers or abstractions for one-time operations
- Don't design for hypothetical future requirements
- Three similar lines of code is better than a premature abstraction
- If something is unused, delete it completely - no compatibility shims""",
    ),
    Rule(
        id="strict-typescript",
        title="Strict TypeScript",
        description="Enforce strict types, no any, explicit return types",
        scope="project",
        category="code-style",
        content="""\
## Strict TypeScript Rules

### MANDATORY:
- NEVER use `any` type - use `unknown` and narrow, or define proper types
- NEVER use `@ts-ignore` or `@ts-expect-error` without an explanatory comment
- All exported functions must have explicit return types
- All function parameters must be typed (no implicit `any`)
- Prefer `interface` over `type` for object shapes
- Use `readonly` for properties that shouldn't change
- Use discriminated unions over type assertions
- Prefer `satisfies` operator over type assertions where possible
- Use `as const` for literal values that shouldn't widen""",
    ),
    Rule(
        id="python-typing",
        title="Python Type Hints",
        description="Use type hints on all function signatures",
        scope="project",
        category="code-style",
        content="""\
## Python Type Hints

### Rules:
- All function/method signatures must include type hints for parameters and return types
- Use `from __future__ import annotations` for modern syntax in older Python versions
- Prefer built-in generics (`list[str]`, `dict[str, int]`) over `typing.List`, `typing.Dict`
- Use `X | None` instead of `Optional[X]`
- Use `X | Y` instead of `Union[X, Y]`
- Complex types should be defined as `TypeAlias` for readability
- Dataclasses or `TypedDict` for structured data, not plain dicts
- Avoid `Any` - use `object` or define proper protocols""",
    ),
    # ── Quality ─────────────────────────────────────────────────────────
    Rule(
        id="error-handling",
        title="Boundary-Only Validation",
        description="Only validate at system boundaries, trust internal code",
        scope="project",
        category="quality",
        content="""\
## Error Handling Philosophy

### Validate at boundaries:
- User input (CLI args, form data, API request bodies)
- External API responses
- File I/O and network operations
- Database query results
- Environment variables and configuration

### Trust internal code:
- Don't add null checks for values that can't be null
- Don't validate function arguments that only your code calls
- Don't add try/catch around code that shouldn't throw
- Don't add fallback values "just in case"
- Let type systems and frameworks do their job

### When you do handle errors:
- Be specific: catch the exact exception, not `Exception` or `Error`
- Fail fast: don't silently swallow errors
- Log context: include what operation failed and why
- Provide actionable messages for user-facing errors""",
    ),
    Rule(
        id="docs-required",
        title="Documentation Required",
        description="Add docstrings to all public functions and classes",
        scope="project",
        category="quality",
        content="""\
## Documentation Requirements

### All new public functions, methods, and classes MUST have docstrings:
- **What** the function does (first line, imperative mood)
- **Parameters** with types and descriptions
- **Returns** with type and description
- **Raises** if it throws specific exceptions

### Rules:
- Keep docstrings concise - don't restate what the code already shows
- Use the project's existing docstring style (Google, NumPy, or reST)
- Module-level docstrings for non-obvious modules
- No docstrings needed for private/internal helpers unless complex
- Update docstrings when you change function behavior""",
    ),
    Rule(
        id="no-emojis",
        title="No Emojis in Code",
        description="Don't add emojis to code, comments, or commit messages",
        scope="global",
        category="quality",
        content="""\
## No Emojis

- Do NOT add emojis to source code, comments, docstrings, or string literals
- Do NOT add emojis to commit messages or PR descriptions
- Do NOT add emojis to documentation files unless the user explicitly asks
- If existing code has emojis, leave them as-is (don't clean up unasked)""",
    ),
]


def get_builtin_rules() -> list[Rule]:
    """Return all built-in rules."""
    return list(BUILTIN_RULES)


def get_rule_by_id(rule_id: str) -> Rule | None:
    """Look up a built-in rule by ID."""
    for rule in BUILTIN_RULES:
        if rule.id == rule_id:
            return rule
    return None
