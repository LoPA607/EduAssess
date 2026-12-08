
import json
import streamlit as st
import pandas as pd
import plotly.express as px
from eduassess.llm import LLMClient
from eduassess.orchestrator import AssessmentOrchestrator
from eduassess.sample_data import SAMPLE_QUESTION, SAMPLE_RUBRIC, SAMPLE_ANSWER

st.set_page_config(page_title="EduAssess AI", page_icon="🎓", layout="wide")
st.title("🎓 EduAssess AI")
st.caption("Multi-agent assessment • rubric alignment • evidence-based formative feedback")

client = LLMClient()
with st.sidebar:
    st.header("Assessment settings")
    st.markdown(f"**Mode:** {'🟢 Live LLM' if client.live else '🟡 Demo heuristic'}")
    if not client.live:
        st.info("Demo mode works without an API key. Its scores are illustrative heuristics, not real grading.")
    st.markdown("---")
    st.markdown("**How it works**")
    st.write("Content evaluator → Rubric evaluator → Visual evaluator (if image) → Critic → Feedback generator")
    st.markdown("---")
    st.caption("For real academic use, require teacher review and validate against a representative expert-labelled dataset.")

if "last_result" not in st.session_state:
    st.session_state.last_result = None

left, right = st.columns([1.05, 0.95], gap="large")
with left:
    st.subheader("1. Assessment input")
    use_sample = st.checkbox("Load sample civil-engineering question", value=True)
    question_default = SAMPLE_QUESTION if use_sample else ""
    question = st.text_area("Question", value=question_default, height=95)
    answer_default = SAMPLE_ANSWER if use_sample else ""
    answer = st.text_area("Student response", value=answer_default, height=190,
                          placeholder="Paste the student's answer here...")
    uploaded = st.file_uploader("Optional handwritten answer / diagram", type=["png","jpg","jpeg","webp"])
    with st.expander("Marking rubric", expanded=True):
        if use_sample:
            rubric = SAMPLE_RUBRIC
            st.dataframe(pd.DataFrame(rubric), use_container_width=True, hide_index=True)
        else:
            rubric_text = st.text_area(
                "Enter one criterion per line as: Criterion | Marks | Description",
                value="Conceptual accuracy | 5 | Correct concepts and definitions\nReasoning | 3 | Logical explanation and supporting reasoning\nClarity | 2 | Clear and structured response",
                height=130
            )
            rubric = []
            for line in rubric_text.splitlines():
                parts = [p.strip() for p in line.split("|", 2)]
                if len(parts) == 3:
                    try:
                        rubric.append({"criterion": parts[0], "max_marks": float(parts[1]), "description": parts[2]})
                    except ValueError:
                        st.warning(f"Could not read marks in line: {line}")
    run = st.button("▶ Evaluate response", type="primary", use_container_width=True)

with right:
    st.subheader("2. Agent workflow")
    st.markdown("""
    <div style="border:1px solid #d7dce2;border-radius:12px;padding:16px">
    <div style="text-align:center;background:#eaf2ff;padding:12px;border-radius:8px"><b>Orchestrator</b><br><small>routes inputs and manages workflow</small></div>
    <div style="text-align:center;padding:5px">↓</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
    <div style="flex:1;min-width:120px;background:#eef5ff;padding:12px;border-radius:8px"><b>Content Agent</b><br><small>concepts & correctness</small></div>
    <div style="flex:1;min-width:120px;background:#edfbf4;padding:12px;border-radius:8px"><b>Rubric Agent</b><br><small>criterion mapping</small></div>
    <div style="flex:1;min-width:120px;background:#fff6e8;padding:12px;border-radius:8px"><b>Vision Agent</b><br><small>image interpretation</small></div>
    </div>
    <div style="text-align:center;padding:5px">↓</div>
    <div style="text-align:center;background:#f4edff;padding:12px;border-radius:8px"><b>Critic / Adjudicator</b><br><small>checks disagreements and evidence</small></div>
    <div style="text-align:center;padding:5px">↓</div>
    <div style="text-align:center;background:#eaf8ef;padding:12px;border-radius:8px"><b>Feedback Agent</b><br><small>personalized improvement plan</small></div>
    </div>
    """, unsafe_allow_html=True)
    st.info("The visual agent is skipped for text-only submissions. In demo mode, uploaded images are not interpreted.")

if run:
    if not question.strip():
        st.error("Please enter a question.")
    elif not answer.strip() and not uploaded:
        st.error("Provide a typed response or upload an image before evaluating.")
    elif not rubric:
        st.error("Please provide at least one valid rubric criterion.")
    elif any(float(r["max_marks"]) <= 0 for r in rubric):
        st.error("Every rubric criterion must have positive marks.")
    else:
        image_bytes = uploaded.getvalue() if uploaded else None
        mime = uploaded.type if uploaded else "image/png"
        with st.spinner("Agents are evaluating the response..."):
            try:
                engine = AssessmentOrchestrator(client)
                result = engine.assess(question, answer, rubric, image_bytes, mime)
                st.session_state.last_result = result
            except Exception as exc:
                st.error(
                    "The selected model provider could not complete the assessment. "
                    "Check the provider status or choose another model in .env, then retry."
                )
                st.caption(f"Provider error: {exc}")

result = st.session_state.last_result
if result:
    st.markdown("---")
    st.subheader("3. Final assessment")
    if result["mode"] == "DEMO HEURISTIC":
        st.warning("DEMO HEURISTIC mode: scores illustrate the workflow only. Configure an API key and validate against human marks before using for assessment.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Awarded marks", f'{result["awarded_marks"]} / {result["total_marks"]}')
    c2.metric("Score", f'{result["percentage"]}%')
    c3.metric("Confidence", f'{result["confidence"]:.0%}')
    c4.metric("Latency", f'{result["latency_seconds"]} s')
    df = pd.DataFrame(result["criterion_results"])
    st.dataframe(df[["criterion","awarded_marks","max_marks","evidence","rationale"]], use_container_width=True, hide_index=True)
    chart_df = df[["criterion","awarded_marks","max_marks"]].melt(
        id_vars="criterion", var_name="Measure", value_name="Marks"
    )
    fig = px.bar(chart_df, x="criterion", y="Marks", color="Measure", barmode="group",
                 title="Marks by rubric criterion")
    st.plotly_chart(fig, use_container_width=True)
    a, b = st.columns(2)
    with a:
        st.markdown("**What went well**")
        for item in result["strengths"] or ["No strengths were confidently identified."]:
            st.write("• " + item)
    with b:
        st.markdown("**What to improve**")
        for item in result["improvements"] or ["Review the rubric and add explicit supporting evidence."]:
            st.write("• " + item)
    st.markdown("**Personalized feedback**")
    st.success(result["personalized_feedback"])
    with st.expander("Inspect agent outputs and audit trail"):
        for agent in result["agent_results"]:
            st.markdown(f"**{agent['agent_name']}**")
            st.write(agent.get("summary",""))
            if agent.get("criteria"):
                st.dataframe(pd.DataFrame(agent["criteria"]), use_container_width=True, hide_index=True)
            for flag in agent.get("flags", []):
                st.caption("⚑ " + flag)
        if result["flags"]:
            st.markdown("**System flags**")
            for flag in result["flags"]:
                st.warning(flag)
    st.download_button("Download assessment JSON", data=json.dumps(result, indent=2),
                       file_name="eduassess_result.json", mime="application/json")
