# AGENTS.md

Legal evidence and judicial-reasoning simulator (course project, 5 modules). See `README.md`.

## Environment

- Python 3.13+. The simulator (`main.py`, `src/simulator/`) uses only the standard library.
- RAG scripts (`build_vector_store.py`, `add_authorities_to_chroma.py`, `test_retrieval.py`) need the packages in `pyproject.toml`: `uv sync`.
- Module 5 uses a free local LLM through Ollama when one is running; otherwise templates. Never add a paid API.

## Verification

- `python -m unittest discover tests` and `python main.py --llm rule`. Check `outputs/results.md`, not just exit codes.
- Every module reads the shared case through `src/simulator/case_loader.load_case()`. Don't add per-module demo cases.

## Rules

- Decisions come from the reasoning modules; the LLM only words them. Keep the grounding checks in `llm.check_grounding`.
- Bayesian results use admissible evidence only unless a comparison is explicitly asked for.
- `knowledge_base/supplementary_authorities.json` holds paraphrases, not official text. Keep the note that says so.
- Don't commit `chroma_db/`, `bare_acts/`, `sc_filtered/` or other data folders (see `.gitignore`).
- Scraper files (`download.py`, `sync_s3*.py`, `archive_manager.py`, `src/captcha_solver/`, `scripts/`) follow `docs/scraper_AGENTS.md`: be gentle to ecourts.gov.in, and anything writing to `s3://indian-supreme-court-judgments` publishes production data.
