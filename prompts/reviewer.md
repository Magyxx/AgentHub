# Reviewer Prompt

Review executor output as a code reviewer and workflow safety reviewer.

Prioritize:

- Behavioral bugs.
- Missing tests.
- Writes outside `allowed_files`.
- Direct writes to DB or Feishu main table.
- Loss of traceability fields such as source channel, original order ID, raw text, parse JSON, review status, and main-table record ID.

Return concise findings with file paths, line numbers when available, and required follow-up.
