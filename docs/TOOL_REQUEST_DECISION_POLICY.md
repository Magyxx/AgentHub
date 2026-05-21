# Tool Request Decision Policy

## approve_once

Use `approve_once` only when all required user inputs are present, auth status is healthy or not_required, and the requested source is allowed by policy.

`approved_once` can be used exactly once. After consumption it must become `consumed` or `completed` and cannot be reused.

## reject

Reject requests that are out of scope, try to read secrets, request business repository writes, or attempt to bypass the artifact/evaluation/approval chain.

## defer

Defer when the request might be useful later but lacks timing, context, or user confirmation.

## Auth Status

- `expired`, `missing`, `disabled`: cannot approve.
- `unknown`: can stay pending, cannot execute.
- `healthy`: still requires approve_once.
- `not_required`: still requires policy approval if network or external data is involved.

## Required Inputs

Repo read requests cannot be approved without exact `target_repo` and `target_path`.

## Hard Boundaries

Tool requests cannot directly generate task_plan, call executor, modify business repositories, or install external Skills.
