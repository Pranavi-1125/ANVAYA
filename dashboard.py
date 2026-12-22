import json

import streamlit as st

from src.config.settings import Settings
from src.core.orchestrator import Orchestrator


st.set_page_config(page_title="ANVAYA", layout="wide")
st.title("ANVAYA Codebase Guardian")

settings = Settings.load()
orchestrator = Orchestrator(settings)

col1, col2 = st.columns([1, 3])
with col1:
    if st.button("Start execution"):
        with st.spinner("Executing workflow"):
            import asyncio
            result = asyncio.run(orchestrator.execute())
        st.success(f"Execution completed: {result['execution_id']}")
    if st.button("Stop execution safely"):
        orchestrator.cancel()
        st.warning("Cancellation requested")

executions = orchestrator.state.list_executions()
st.subheader("System Status")
st.json({"backend": "omega" if orchestrator.omega.available() else "local",
         "github_configured": bool(settings.repository),
         "sonar_configured": bool(settings.sonar_project_key)})

st.subheader("Recent Executions")
st.dataframe(executions, use_container_width=True)

if executions:
    selected = st.selectbox("Execution", [item["id"] for item in executions])
    summary = orchestrator.state.execution_summary(selected)
    st.subheader("Execution Details")
    st.json(summary)
    report = summary.get("report")
