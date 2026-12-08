# EduAssess AI — Multi-Agent Educational Assessment

A runnable engineering project demonstrating a LangGraph-based multi-agent assessment workflow, collaborative rubric-based assessment, critic/adjudication, optional vision-language input, personalized feedback, and a single-agent baseline.

## Important scope note
- **Demo mode (no API key):** runs end-to-end with deterministic keyword-coverage heuristics. It proves the software workflow, not valid grading quality. It does not interpret uploaded images.
- **Live mode (API key configured):** calls an OpenAI-compatible model for content evaluation, rubric alignment, critic adjudication, feedback, and image interpretation when an image is uploaded.
- The included benchmark is a small **synthetic teaching fixture**. Do not report its results as evidence of real-world validity. Replace/expand it with anonymized, expert-labelled student responses before making research claims.
- AI scores must be reviewed by a teacher before consequential use.

## 1. Requirements
- Python 3.10 or newer (3.11 recommended)
- Internet access only for installing packages and optional API calls
- Optional model API key for live LLM/VLM evaluation

## 2. Setup (macOS / Linux)
```bash
cd EduAssess_AI_Project
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Setup (Windows PowerShell)
```powershell
cd EduAssess_AI_Project
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Run in demo mode (no key needed)
```bash
streamlit run app.py
```
Open the local URL printed in the terminal (normally http://localhost:8501). Keep the sample question selected and click **Evaluate response**.

## 5. Enable live LLM and vision-language assessment
1. Copy `.env.example` to `.env`.
2. Set `LLM_PROVIDER` to `gemini`, `groq`, or `openai`, then add the matching API key:
   - Gemini: `GEMINI_API_KEY` and optionally `GEMINI_MODEL`
   - Groq: `GROQ_API_KEY` and optionally `GROQ_MODEL`
   - OpenAI: `OPENAI_API_KEY` and optionally `OPENAI_MODEL`
3. Restart Streamlit.
4. The sidebar should display **Live LLM**.
5. Upload a PNG/JPG/WebP response to activate the visual agent.

Never commit `.env` or expose your API key. If your provider does not support JSON response format or image input, adapt `eduassess/llm.py` to its API.

## 6. Run tests
```bash
pytest -q
```

## 7. Run the baseline comparison
```bash
python evaluate.py
```
The script compares single-agent and multi-agent total marks against the synthetic expert reference labels. It prints MAE, RMSE and latency, and saves `reports/benchmark_results.csv`. In demo mode, this only checks the demonstration heuristics. For a defensible experiment, create a larger dataset with at least two independent human markers, adjudicated reference scores, and student consent/anonymization.

## 8. Folder structure
```text
EduAssess_AI_Project/
├── app.py
├── evaluate.py
├── requirements.txt
├── .env.example
├── README.md
├── eduassess/
│   ├── agents.py
│   ├── llm.py
│   ├── orchestrator.py
│   ├── prompts.py
│   ├── sample_data.py
│   └── schemas.py
├── data/
│   └── benchmark.jsonl
├── tests/
│   └── test_core.py
└── reports/
    ├── benchmark_results.csv  (generated after running evaluate.py)
    └── benchmark_summary.json (generated after running evaluate.py)
```

## 9. Architecture and execution order
The workflow is implemented as a compiled **LangGraph** state graph:
1. Orchestrator receives question, response, rubric and optional image.
2. Content Evaluator, Rubric Evaluator and Visual Evaluator run as specialist branches.
3. LangGraph joins the specialist branches at the Critic/Adjudicator node.
4. The critic checks disagreements, unsupported claims and evidence coverage.
5. Feedback Agent creates strengths and actionable improvement points.
6. Streamlit renders marks, criterion evidence, audit trail and downloadable JSON.

The demo critic averages two heuristic scores and flags large differences. In live mode, it uses an LLM adjudication prompt and receives the other agents' structured outputs. Each result records the workflow engine and parallel specialist execution.

## 10. Suggested extensions
- Add OCR and handwriting confidence / abstention thresholds.
- Use calibrated confidence and teacher override.
- Add multi-marker inter-rater reliability (Cohen's kappa / ICC where appropriate).
- Add retrieval of course notes with citations (RAG).
- Add persistent teacher/student accounts and a database.
- Add fairness audits across language proficiency and accessibility needs.

## 11. Troubleshooting
- `streamlit: command not found`: activate the virtual environment and run `python -m streamlit run app.py`.
- API key not detected: check `.env` is in the project root and named exactly `.env`; restart the app.
- Model/API error: confirm model availability, billing/quota, image support and JSON mode support.
- Port busy: run `python -m streamlit run app.py --server.port 8502`.
- Package install error: use Python 3.10/3.11 and install in a fresh virtual environment.
