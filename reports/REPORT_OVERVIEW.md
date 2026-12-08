# Multi-Agent AI for Educational Assessment

## Collaborative Reasoning, Rubric Alignment, and Personalized Feedback

**Course:** Generative AI and Agentic AI  
**System:** EduAssess AI  
**Implementation:** Python, Streamlit, LangGraph, OpenAI-compatible LLM/VLM APIs

## Abstract

EduAssess AI is an engineering prototype for formative educational assessment. It accepts a question, a marking rubric, a typed student answer, and optionally an image containing handwritten work or diagrams. A LangGraph state graph coordinates three specialist evaluators: a content evaluator, a rubric-alignment evaluator, and an optional visual evaluator. Their structured outputs are joined by a critic/adjudicator that checks evidence, disagreements, and unsupported claims. A feedback agent then produces strengths, improvement actions, and personalized formative feedback.

The project is designed to demonstrate an inspectable agentic architecture rather than claim autonomous or high-stakes grading. The interface exposes criterion-level marks, evidence, rationales, confidence, flags, workflow metadata, and a downloadable JSON audit record. A single-agent baseline and benchmark runner compare total-score error and latency against a small synthetic reference fixture.

## Problem statement

Traditional automated short-answer grading often produces a single opaque score. This makes it difficult to determine whether the score follows the rubric, whether evidence was actually present, and how a learner can improve. The engineering problem is to design a modular multi-agent system that separates assessment responsibilities, preserves evidence, detects disagreement, and produces useful formative feedback.

## Aim and objectives

**Aim:** Design and implement a multi-agent AI framework for rubric-based educational assessment.

**Objectives**

1. Implement independent specialist agents for conceptual correctness, rubric alignment, and visual evidence.
2. Coordinate the agents using an explicit LangGraph state graph.
3. Use a critic/adjudicator to compare evidence and produce defensible criterion marks.
4. Generate actionable, non-shaming personalized feedback.
5. Provide an inspectable Streamlit interface and JSON audit output.
6. Compare the multi-agent workflow with a single-agent baseline.
7. Measure score error, latency, confidence, evidence coverage, and failure flags.

## System architecture

```text
Question + Answer + Rubric + Optional Image
                    |
        LangGraph START state
          /          |          \
 Content Agent  Rubric Agent  Visual Agent
          \          |          /
             Critic / Adjudicator
                      |
              Feedback Generator
                      |
       Marks + Evidence + Feedback + Audit JSON
```

### Agent responsibilities

| Agent | Responsibility | Output |
|---|---|---|
| Content Evaluator | Checks conceptual correctness, completeness, and reasoning | Criterion marks, evidence, rationale, confidence |
| Rubric Alignment Agent | Independently maps response evidence to rubric criteria | Criterion alignment and flags |
| Visual Response Agent | Interprets uploaded handwriting, diagrams, labels, and equations when a vision model is available | Transcription, visible evidence, uncertainty |
| Critic/Adjudicator | Compares specialist outputs and rejects unsupported marks | Final criterion marks, disagreement flags |
| Feedback Generator | Converts the adjudicated result into formative guidance | Strengths, improvements, personalized feedback |

The content, rubric, and visual branches are independent LangGraph nodes and can execute concurrently. The critic depends on all three branches, and feedback depends on the critic. The result records `workflow_engine: LangGraph` and `specialist_agents_parallel: true`.

## Technical implementation

- **Frontend:** Streamlit.
- **Orchestration:** LangGraph `StateGraph` with explicit state and dependencies.
- **Model adapter:** OpenAI-compatible Python client.
- **Providers:** OpenAI, Gemini, and Groq through environment configuration.
- **Structured output:** JSON response mode plus normalization and bounds checking.
- **Evaluation:** pandas and scikit-learn MAE/RMSE calculations.
- **Testing:** pytest.
- **Security:** API keys are loaded from `.env`, excluded from version control, and never included in assessment results.

## Execution workflow

1. Validate that a question, rubric, and typed answer or image are present.
2. Build the LangGraph input state.
3. Run specialist evaluators.
4. Normalize criterion names, marks, confidence values, and feedback lists.
5. Adjudicate scores using evidence and disagreement flags.
6. Generate formative feedback.
7. Calculate total marks, percentage, confidence, latency, and flags.
8. Render the result and allow JSON download.

## Evaluation methodology

The repository includes an eight-item synthetic benchmark with rubric definitions and manually supplied reference total marks. The runner compares:

- Single-agent baseline MAE and RMSE.
- Multi-agent MAE and RMSE.
- Mean latency for both approaches.
- Per-item absolute error.

The benchmark is intentionally labelled as a teaching fixture. It is not a representative student dataset and cannot establish grading validity, fairness, or multi-agent superiority. A proper course experiment should use anonymized responses, at least two independent human markers, adjudicated reference marks, and human ratings of feedback quality.

### Recommended research metrics

1. **Rubric alignment:** criterion-level agreement or weighted absolute error.
2. **Score accuracy:** MAE, RMSE, correlation, and exact/near agreement.
3. **Feedback quality:** blinded teacher ratings for correctness, specificity, actionability, and tone.
4. **Consistency:** repeated-run variance at fixed model settings.
5. **Efficiency:** latency, token usage, and API cost.
6. **Safety:** abstention rate for unreadable images and unsupported evidence.

## Limitations and ethical safeguards

- LLM outputs can be wrong, biased, or overconfident.
- Specialist agents may share the same model biases and correlated errors.
- Image assessment depends on resolution, handwriting, lighting, and model capability.
- Confidence values are not statistically calibrated probabilities.
- Synthetic benchmark results are not evidence of real-world performance.
- Human review is required before consequential academic decisions.
- Student data should be anonymized, processed with consent, and retained only as long as necessary.

## Demonstration scenarios

1. **Correct answer:** Full or near-full marks with evidence for every criterion.
2. **Half response:** Partial marks where one criterion is missing or uncertain.
3. **Incorrect answer:** Low marks and improvement feedback identifying misconceptions.
4. **Image-only answer:** Vision agent transcribes visible work and flags unreadable evidence.
5. **Provider failure:** The UI shows an actionable provider error rather than a raw traceback.

## Conclusion

EduAssess AI fulfils the proposed course topic by implementing a real multi-agent, rubric-aware, evidence-preserving assessment workflow. The project is suitable as an engineering demonstration and a foundation for a controlled evaluation study. Its claims should remain limited to workflow capability until a larger expert-labelled dataset and human feedback-quality study are completed.
