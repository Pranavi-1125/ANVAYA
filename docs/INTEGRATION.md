# Team A Integration Guide

Team A-owned agent source files should not be modified by this subsystem.

## Registration

After Team A creates an agent implementation, register it by its exact workflow name:

- `Documentation Analyst`
- `Documentation Updater`
- `Test Reliability Analyst`
- `Fix and Verification Agent`

Both `run(context)` and callable classes are supported. The orchestrator expects a dictionary result:

```json
{
  "agent": "AgentName",
  "status": "success",
  "findings": [],
  "recommendations": [],
  "actions_taken": [],
  "metadata": {}
}
```

## Context

The context contains `execution_id`, `repository`, `approval`, repository metadata, repository inspection,
and previously collected findings/recommendations.

## Approval

The fix and verification agent can inspect findings and return proposed actions, but ANVAYA does not execute
shell commands or Git writes unless `ANVAYA_EXECUTION_APPROVAL=true`.
