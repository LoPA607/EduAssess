
"""LangGraph-based multi-agent workflow orchestration."""
import time
from typing import Any, TypedDict
from .agents import ContentEvaluator, RubricEvaluator, VisualEvaluator, CriticAgent, FeedbackAgent

class AssessmentState(TypedDict, total=False):
    question: str
    answer: str
    rubric: list[dict[str, Any]]
    image_bytes: bytes | None
    image_mime: str
    content_result: dict[str, Any]
    rubric_result: dict[str, Any]
    visual_result: dict[str, Any]
    critic_result: dict[str, Any]
    feedback: dict[str, Any]

class AssessmentOrchestrator:
    def __init__(self, client):
        self.client = client
        self.content = ContentEvaluator()
        self.rubric = RubricEvaluator()
        self.visual = VisualEvaluator()
        self.critic = CriticAgent()
        self.feedback = FeedbackAgent()
        self.graph = self._build_graph()

    def _build_graph(self):
        from langgraph.graph import END, START, StateGraph

        graph = StateGraph(AssessmentState)

        def content_node(state):
            return {"content_result": self.content.run(
                self.client, state["question"], state["answer"], state["rubric"]
            )}

        def rubric_node(state):
            return {"rubric_result": self.rubric.run(
                self.client, state["question"], state["answer"], state["rubric"]
            )}

        def visual_node(state):
            return {"visual_result": self.visual.run(
                self.client, state["question"], state["answer"], state["rubric"],
                state.get("image_bytes"), state.get("image_mime", "image/png")
            )}

        def critic_node(state):
            return {"critic_result": self.critic.run(
                self.client, state["question"], state["answer"], state["rubric"],
                state["content_result"], state["rubric_result"], state["visual_result"]
            )}

        def feedback_node(state):
            return {"feedback": self.feedback.run(
                self.client, state["question"], state["answer"], state["critic_result"]
            )}

        graph.add_node("content_evaluator", content_node)
        graph.add_node("rubric_evaluator", rubric_node)
        graph.add_node("visual_evaluator", visual_node)
        graph.add_node("critic_adjudicator", critic_node)
        graph.add_node("feedback_generator", feedback_node)
        graph.add_edge(START, "content_evaluator")
        graph.add_edge(START, "rubric_evaluator")
        graph.add_edge(START, "visual_evaluator")
        graph.add_edge(["content_evaluator", "rubric_evaluator", "visual_evaluator"], "critic_adjudicator")
        graph.add_edge("critic_adjudicator", "feedback_generator")
        graph.add_edge("feedback_generator", END)
        return graph.compile()

    def assess(self, question, answer, rubric, image_bytes=None, image_mime="image/png"):
        started = time.perf_counter()
        state = self.graph.invoke({
            "question": question, "answer": answer, "rubric": rubric,
            "image_bytes": image_bytes, "image_mime": image_mime,
        })
        content_result = state["content_result"]
        rubric_result = state["rubric_result"]
        visual_result = state["visual_result"]
        critic_result = state["critic_result"]
        feedback = state["feedback"]
        total = sum(x["max_marks"] for x in critic_result["criteria"])
        awarded = sum(x["awarded_marks"] for x in critic_result["criteria"])
        flags = []
        for item in [content_result, rubric_result, visual_result, critic_result]:
            flags.extend(item.get("flags", []))
        if not self.client.live:
            flags.append("Live LLM is disabled. Configure OPENAI_API_KEY for model-based assessment.")
        latency = time.perf_counter() - started
        return {
            "question": question, "total_marks": total, "awarded_marks": round(awarded, 2),
            "percentage": round((awarded / total * 100), 2) if total else 0,
            "criterion_results": critic_result["criteria"],
            "strengths": feedback.get("strengths", critic_result.get("strengths", [])),
            "improvements": feedback.get("improvements", critic_result.get("improvements", [])),
            "personalized_feedback": feedback.get("personalized_feedback", ""),
            "confidence": min(1.0, max(0.0, float(critic_result.get("confidence", 0.5)))),
            "flags": list(dict.fromkeys(flags)),
            "agent_results": [content_result, rubric_result, visual_result, critic_result],
            "latency_seconds": round(latency, 3),
            "mode": "LIVE LLM" if self.client.live else "DEMO HEURISTIC",
            "workflow_engine": "LangGraph",
            "specialist_agents_parallel": True,
        }

class SingleAgentBaseline:
    """Baseline used for the experiment. Uses one model call or the content heuristic."""
    def __init__(self, client):
        self.client = client

    def assess(self, question, answer, rubric):
        import time
        from . import prompts
        from .agents import _evaluation_input, normalize_criteria, _demo_agent
        started = time.perf_counter()
        if self.client.live:
            data = self.client.complete_json(prompts.SINGLE_SYSTEM, _evaluation_input(question, answer, rubric))
            criteria = normalize_criteria(data.get("criteria", []), rubric)
            feedback = data.get("personalized_feedback", "")
            strengths = data.get("strengths", [])
            improvements = data.get("improvements", [])
        else:
            result = _demo_agent("Single Agent Baseline", answer, rubric, "content")
            criteria = result["criteria"]
            feedback = "Demo baseline: heuristic evaluation. Configure an API model for LLM assessment."
            strengths, improvements = [], []
        total = sum(x["max_marks"] for x in criteria)
        awarded = sum(x["awarded_marks"] for x in criteria)
        return {
            "awarded_marks": awarded, "total_marks": total,
            "criteria": criteria, "feedback": feedback,
            "strengths": strengths, "improvements": improvements,
            "latency_seconds": round(time.perf_counter()-started, 3)
        }
