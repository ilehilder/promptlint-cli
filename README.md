# promptlint-cli

Prompt files for RPC endpoint assistants drift: a heading gets copied twice,
a "Tools" section loses its body, and one paragraph grows past the model
window. This linter walks the markdown, applies five structural rules, and
reports findings with line numbers.

## Rules

- `PL001` empty section: heading with no body before the next heading.
- `PL002` duplicate heading: same normalized title appears twice.
- `PL003` line too long: one line above `--max-line` characters.
- `PL004` token budget exceeded: file estimate above `--max-tokens`.
- `PL005` unresolved placeholder: a `[[NAME]]` token left in the text.

## Behaviour

- Headings inside fenced code blocks are skipped.
- Token counts use a character/4 estimate, not a real tokenizer.
- Titles compare case-insensitively with collapsed whitespace.
- Directories are scanned for `*.md`, sorted by path.
- Missing paths abort the run with exit code `2`.

## Usage

    promptlint prompts/*.md --max-tokens 800

    prompts/rpc-tools.md:14: PL002 duplicate heading: Tools
    prompts/rpc-tools.md: 1 issue(s), 431 tokens

    promptlint prompts/ --json | python -m json.tool

Exit codes: `0` clean, `1` findings at or above `--fail-on`, `2` bad usage.

## Caveats

- Setext headings are not parsed; only ATX `#` headings count.
- The token estimate is stable but not model specific.
- Findings are read-only; there is no autofix.

## Tests

    python -m unittest discover -s tests

Source: https://github.com/ilehilder/promptlint-cli
