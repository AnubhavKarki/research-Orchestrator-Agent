# Research Orchestrator

Production-style multi-agent research pipeline built with [CrewAI](https://github.com/crewAIInc/crewAI). A planner decomposes a user query into main and secondary research tracks. Two researcher agents execute those tracks in parallel using web search and scraping. Dedicated fact-checkers validate each branch before a report writer synthesizes a cited Markdown report, optional data visualizations, and strict structural guardrails.

**Author:** [Anubhav Karki](https://github.com/AnubhavKarki)

## Why this exists

Automated research fails when a single agent both searches and writes: context is lost, sources blur together, and hallucinations slip through. This project separates concerns across specialized agents, runs independent research tasks concurrently where the framework allows, validates outputs before synthesis, and enforces report shape with a programmatic guardrail so deliverables stay consistent and reviewable.

## Architecture

| Stage | Agent | Responsibility |
|-------|--------|------------------|
| 1 | Research Planner | Parses `{user_query}` into MAIN and SECONDARY topics, priorities, and success criteria. |
| 2a / 2b | Topic Researcher (parallel tasks) | Exa search plus site scraping for main and secondary tracks, with citations. |
| 3a / 3b | Fact Checker | Cross-checks each branch, surfaces conflicts, and preserves numeric material suitable for charts. |
| 4 | Report Writer | Merges validated findings, invokes the chart tool when numbers support it, writes `final_report.md`. |

**Orchestration:** `Process.sequential` at the crew level orders high-level stages while `async_execution=True` on the two research tasks lets CrewAI schedule those research steps without waiting for one branch to finish before the other starts.

**Memory:** Crew memory is enabled so later steps can reuse condensed context from earlier task outputs where the runtime supports it.

**Knowledge:** A `TextFileKnowledgeSource` loads `knowledge/user_preference.txt` so agents can align tone and format with stored preferences (prototype persona file included).

**Guardrail:** `write_report_guardrail` rejects report drafts unless Markdown includes recognizable Summary, Insights or Recommendations, and Citations or References sections, reducing incomplete submissions.

**Charts:** `ChartGeneratorTool` sends validated text to an LLM to propose a JSON array of chart specs, then renders PNGs with Matplotlib and Seaborn under `plots/`. The report task instructs the writer to embed paths relative to the project root.

## Repository layout

```
ParallelDeepResearchAgent/
  main.py                      # CLI: run, train, replay, test
  parallel_deep_research/
    crew.py                    # Agents, tasks, crew wiring
    config/
      agents.yaml
      tasks.yaml
    guardrails/
      guardrails.py
    tools/
      chart_generator_tool.py
    utils.py                   # Environment-based API key loading
  knowledge/
    user_preference.txt        # Persona and format preferences for RAG-style injection
  plots/                       # Created at runtime when charts are generated
  final_report.md              # Created at runtime after a successful run
```

## Prerequisites

- Python 3.10+
- [OpenAI](https://platform.openai.com/) API access (used by CrewAI and the chart extraction step)
- [Exa](https://exa.ai/) API key for `EXASearchTool` and compatible `crewai-tools` integration

## Local setup

From this directory:

```bash
python3.10 -m venv venv310
source venv310/bin/activate   # Windows: venv310\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set `OPENAI_API_KEY` and `EXA_API_KEY`. Optional variables are documented in `.env.example`.

Run the default research job:

```bash
python main.py run
```

Artifacts:

- `final_report.md` in the project root
- PNG charts under `plots/` when the validated research text contains plottable numbers

Override the query by editing the `inputs` dict in `main.py` inside `run()` or by extending the CLI to accept JSON or argv (straightforward addition for your deployment).

## Deployable operation

This repo is a stateless worker: no database is required. A practical deployment pattern:

1. **Container:** Use an official Python 3.10 slim image, copy the project, `pip install -r requirements.txt`, and set secrets via the platform (Kubernetes Secrets, AWS ECS secrets, Fly.io secrets, etc.), not baked into the image.
2. **Entry command:** `python main.py run` with working directory set to the app root so `config/`, `knowledge/`, and output paths resolve correctly.
3. **Storage:** Mount a writable volume or sync `final_report.md` and `plots/` to object storage (S3, GCS, Azure Blob) after the run if you need durable artifacts.
4. **Scheduling:** Run on a queue (Celery, Cloud Tasks, Step Functions) or on a cron job for recurring research briefs.
5. **Observability:** CrewAI tracing is disabled in code for a quiet default; enable platform-level logging around the process and capture stdout from agents when `verbose=True`.

For long-running or bursty workloads, cap concurrency at the orchestrator and respect provider rate limits (`max_rpm` and `max_iter` are set on researcher and checker agents).

## Commands

| Command | Purpose |
|---------|---------|
| `python main.py run` | Full crew execution with the configured inputs |
| `python main.py train <n> <file>` | Crew training hook (CrewAI API) |
| `python main.py replay <task_id>` | Replay from a task id |
| `python main.py test <n> <model>` | Test hook with iteration count and model name |

## Technical stack

- **CrewAI** for agent, task, crew, and tool abstractions
- **crewai-tools** for `EXASearchTool` and `ScrapeWebsiteTool`
- **exa-py** (required peer dependency for Exa search in current `crewai-tools` releases)
- **OpenAI-compatible models** via CrewAI LLM configuration (`gpt-4o-mini` for agents by default; chart extraction defaults to the same, overridable with `CHART_LLM_MODEL`)
- **Pandas, Matplotlib, Seaborn** for chart generation
- **python-dotenv** for local secret loading from `.env`

## License

See [LICENSE](LICENSE) (MIT).

## Acknowledgment

This software uses third-party APIs (OpenAI, Exa) and open-source libraries; their terms and pricing apply when you run the project.
