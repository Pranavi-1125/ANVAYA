# ANVAYA

ANVAYA is an autonomous codebase guardian infrastructure that coordinates independently developed agents.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e .
copy .env.example .env
python -m pytest -q
python demo_e2e.py
streamlit run dashboard.py
```

## Execution

The orchestrator discovers Team A agents through `src.agents.AgentFactory`. It executes repository inspection,
documentation analysis, test reliability analysis, documentation proposals, Tirion patch generation,
fix verification, SonarQube analysis, result collection and report generation.

## Agent Contract

Agents implement `run(context: dict) -> dict` and return `success`, `warning`, `failed`, or `skipped`.
The infrastructure validates result shape and preserves findings, recommendations, actions, metadata and errors.

## External Integrations

- **Omega:** uses the official `omega-client` Python package against `ANVAYA_OMEGA_ENDPOINT` with a bearer token.
  Set `ANVAYA_OMEGA_ENTRY_ID` when the deployment exposes multiple runnable entries.
- **Tirion:** uses the official installed Tirion CLI boundary. The adapter does not substitute an OpenAI call.
  Non-interactive patch automation remains explicitly limited until an official supported automation contract is verified.
- **SonarQube Cloud:** consumes quality gate and issue APIs through environment variables. A failed quality gate
  changes the execution final status to `quality_gate_failed`.

## Safety

Proposed changes default to `DRY_RUN`. `ANVAYA_EXECUTION_APPROVAL=true` is required for explicit application,
and code modifications remain isolated from automatic shell-command execution.

## Documentation

- [Team A Integration](/docs/INTEGRATION.md)
