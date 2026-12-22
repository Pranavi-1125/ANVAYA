# Team A Integration Guide

Team A-owned agent source and shared contract files must not be modified by orchestration integration.

## Registration

The orchestrator uses `AgentFactory.create(...)`:

- `documentation_analyst`
- `documentation_updater`
- `test_reliability_analyst`
- `fix_verification`

The public result contract is:

```json
{
  "agent": "AgentName",
  "status": "success",
  "findings": [],
  "recommendations": [],
  "actions_taken": [],
  "metadata": {},
  "error": null
}
```

## Context

ANVAYA passes `execution_id`, `repository_path`, `repository`, `approved`, `approval`, `mode`,
`repeated_runs`, `allow_untrusted_execution`, accumulated `findings`, and accumulated `recommendations`.

## Status Handling

`success`, `warning`, `failed`, and `skipped` are preserved. Failed agents can be retried according to
`ANVAYA_AGENT_RETRIES`, and the final execution continues with collected results instead of losing state.

## Approval

Documentation and fix agents receive `approved=false` by default. Human approval is explicitly required
before an apply mode or fix execution is enabled.
