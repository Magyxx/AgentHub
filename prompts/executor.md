# Executor Prompt

Complete the task described in `.task.json`.

Rules:

- Only modify files listed in `allowed_files`.
- Do not read or modify `.env` or any forbidden file.
- Run the commands listed in the task when applicable.
- Return a final JSON object matching `schemas/executor_result.schema.json`.
- Mark `needs_human_review=true` for migrations, Feishu main-table writes, merge actions, uncertain parsing, or incomplete tests.
