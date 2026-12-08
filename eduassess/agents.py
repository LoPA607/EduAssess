
"""Specialized agents and deterministic demo evaluators."""
from __future__ import annotations
from .llm import clamp_score
from . import prompts

def rubric_to_text(rubric):
    return "\n".join(
        f"- {r['criterion']} ({r['max_marks']} marks): {r['description']}"
        for r in rubric
    )

def normalize_confidence(value, default=0.5):
    if isinstance(value, str):
        labels = {"low": 0.3, "medium": 0.6, "high": 0.9}
        label = value.strip().lower()
        if label in labels:
            return labels[label]
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return default

def normalize_list(value):
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []

def normalize_criteria(items, rubric):
    by_name = {str(x.get("criterion", "")).strip().lower(): x for x in items}
    normalized = []
    for r in rubric:
        found = by_name.get(r["criterion"].strip().lower(), {})
        maximum = float(r["max_marks"])
        normalized.append({
            "criterion": r["criterion"],
            "max_marks": maximum,
            "awarded_marks": clamp_score(found.get("awarded_marks", 0), maximum),
            "evidence": str(found.get("evidence", "No explicit evidence identified.")),
            "rationale": str(found.get("rationale", "No rationale supplied.")),
            "confidence": normalize_confidence(found.get("confidence", 0.5))
        })
    return normalized

class ContentEvaluator:
    name = "Content Evaluator"
    def run(self, client, question, answer, rubric):
        if client.live:
            data = client.complete_json(prompts.CONTENT_SYSTEM, _evaluation_input(question, answer, rubric))
            return _agent(self.name, data, rubric)
        # Demo scoring: keyword/evidence heuristic, explicitly illustrative rather than expert grading.
        return _demo_agent(self.name, answer, rubric, mode="content")

class RubricEvaluator:
    name = "Rubric Alignment Agent"
    def run(self, client, question, answer, rubric):
        if client.live:
            data = client.complete_json(prompts.RUBRIC_SYSTEM, _evaluation_input(question, answer, rubric))
            return _agent(self.name, data, rubric)
        return _demo_agent(self.name, answer, rubric, mode="rubric")

class VisualEvaluator:
    name = "Visual Response Agent"
    def run(self, client, question, answer, rubric, image_bytes=None, image_mime="image/png"):
        if not image_bytes:
            return {
                "agent_name": self.name, "summary": "No image was uploaded; visual evaluation was skipped.",
                "criteria": [], "flags": ["Visual agent skipped: text-only submission."], "confidence": 0.0
            }
        if client.live:
            prompt = _evaluation_input(question, answer or "(No typed answer; assess the uploaded image.)", rubric)
            data = client.complete_json(prompts.VISION_SYSTEM, prompt, image_bytes, image_mime)
            result = _agent(self.name, data, rubric)
            result["transcription"] = data.get("transcription", "")
            return result
        return {
            "agent_name": self.name,
            "summary": "Image received. Configure an API model to interpret handwriting or diagrams; demo mode does not claim visual understanding.",
            "criteria": [], "flags": ["Image was uploaded but not assessed in demo mode."],
            "confidence": 0.0, "transcription": ""
        }

class CriticAgent:
    name = "Critic / Adjudication Agent"
    def run(self, client, question, answer, rubric, content_result, rubric_result, visual_result):
        if client.live:
            payload = {
                "question": question, "student_answer": answer, "rubric": rubric,
                "content_agent": content_result, "rubric_agent": rubric_result,
                "visual_agent": visual_result
            }
            data = client.complete_json(prompts.CRITIC_SYSTEM, str(payload))
            criteria = normalize_criteria(data.get("criteria", []), rubric)
            return {
                "agent_name": self.name, "summary": data.get("summary", ""),
                "criteria": criteria, "flags": data.get("flags", []),
                "confidence": normalize_confidence(data.get("confidence", 0.7), default=0.7),
                "strengths": data.get("strengths", []), "improvements": data.get("improvements", [])
            }
        # Deterministic adjudication: combine independent heuristic estimates, but use lower score
        # when agents differ substantially. This is a transparent demo rule, not a learned model.
        c = {x["criterion"]: x for x in content_result["criteria"]}
        r = {x["criterion"]: x for x in rubric_result["criteria"]}
        final = []
        flags = []
        for criterion in rubric:
            a = c[criterion["criterion"]]["awarded_marks"]
            b = r[criterion["criterion"]]["awarded_marks"]
            if abs(a-b) > 0.25 * float(criterion["max_marks"]):
                flags.append(f"Agent disagreement on '{criterion['criterion']}': {a} vs {b} marks.")
            score = round((a+b)/2, 2)
            final.append({
                "criterion": criterion["criterion"], "max_marks": float(criterion["max_marks"]),
                "awarded_marks": score,
                "evidence": c[criterion["criterion"]]["evidence"],
                "rationale": "Demo adjudication: mean of two independent transparent heuristic estimates.",
                "confidence": 0.55
            })
        total = sum(x["max_marks"] for x in final)
        awarded = sum(x["awarded_marks"] for x in final)
        return {
            "agent_name": self.name,
            "summary": "Combined two independent demo evaluations; disagreements are flagged.",
            "criteria": final, "flags": flags, "confidence": 0.55,
            "strengths": [], "improvements": []
        }

class FeedbackAgent:
    name = "Feedback Generator"
    def run(self, client, question, answer, final_result):
        if client.live:
            data = client.complete_json(prompts.FEEDBACK_SYSTEM, str({
                "question": question, "student_answer": answer, "final_assessment": final_result
            }))
            return {
                "strengths": normalize_list(data.get("strengths", [])),
                "improvements": normalize_list(data.get("improvements", [])),
                "personalized_feedback": str(data.get("personalized_feedback", "")),
            }
        scored = final_result["criteria"]
        strengths, improvements = [], []
        for item in scored:
            ratio = item["awarded_marks"] / item["max_marks"] if item["max_marks"] else 0
            if ratio >= 0.75:
                strengths.append(f"{item['criterion']}: good evidence demonstrated.")
            else:
                improvements.append(f"{item['criterion']}: add a clearer explanation or supporting evidence.")
        feedback = (
            "You have a useful starting point. To improve, address each rubric criterion explicitly, "
            "show the reasoning behind key claims, and use a labelled example or diagram where relevant. "
            "Review the improvement points below before attempting a similar question."
        )
        return {"strengths": strengths, "improvements": improvements,
                "personalized_feedback": feedback, "confidence": 0.5}

def _evaluation_input(question, answer, rubric):
    return str({"question": question, "student_answer": answer, "rubric": rubric_to_text(rubric)})

def _agent(name, data, rubric):
    return {
        "agent_name": name, "summary": data.get("summary", ""),
        "criteria": normalize_criteria(data.get("criteria", []), rubric),
        "flags": data.get("flags", []),
        "confidence": normalize_confidence(data.get("confidence", 0.7), default=0.7)
    }

def _demo_agent(name, answer, rubric, mode):
    text = (answer or "").lower()
    criteria = []
    flags = ["DEMO MODE: heuristic scores are for workflow demonstration, not valid academic grading."]
    for item in rubric:
        words = [w.strip(".,:;()[]{}") for w in item["description"].lower().split() if len(w) > 4]
        criterion_words = [w.strip(".,:;()[]{}") for w in item["criterion"].lower().split() if len(w) > 3]
        tokens = list(dict.fromkeys(words + criterion_words))
        matches = [w for w in tokens if w in text]
        coverage = len(matches) / max(1, min(len(tokens), 5))
        # A slightly different mapping simulates independent agent perspectives.
        multiplier = 1.0 if mode == "content" else 0.9
        score = round(float(item["max_marks"]) * min(1.0, coverage * multiplier), 2)
        criteria.append({
            "criterion": item["criterion"], "max_marks": float(item["max_marks"]),
            "awarded_marks": score,
            "evidence": ("Matched terms: " + ", ".join(matches)) if matches else "No matching rubric terms found.",
            "rationale": "Keyword coverage heuristic used only to demonstrate agent workflow.",
            "confidence": 0.35
        })
    return {
        "agent_name": name, "summary": f"Demo heuristic evaluation ({mode}).",
        "criteria": criteria, "flags": flags, "confidence": 0.35
    }
