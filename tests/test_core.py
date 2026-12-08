
from eduassess.sample_data import SAMPLE_QUESTION, SAMPLE_ANSWER, SAMPLE_RUBRIC
from eduassess.llm import LLMClient
from eduassess.orchestrator import AssessmentOrchestrator, SingleAgentBaseline

def test_multi_agent_returns_valid_marks():
    client = LLMClient()
    result = AssessmentOrchestrator(client).assess(SAMPLE_QUESTION, SAMPLE_ANSWER, SAMPLE_RUBRIC)
    assert result["total_marks"] == 10
    assert 0 <= result["awarded_marks"] <= result["total_marks"]
    assert len(result["criterion_results"]) == len(SAMPLE_RUBRIC)
    assert result["mode"] in ("LIVE LLM", "DEMO HEURISTIC")
    assert result["workflow_engine"] == "LangGraph"
    assert result["specialist_agents_parallel"] is True

def test_single_agent_baseline():
    client = LLMClient()
    result = SingleAgentBaseline(client).assess(SAMPLE_QUESTION, SAMPLE_ANSWER, SAMPLE_RUBRIC)
    assert result["total_marks"] == 10
    assert 0 <= result["awarded_marks"] <= 10
