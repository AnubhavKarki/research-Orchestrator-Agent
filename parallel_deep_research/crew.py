import os
from pathlib import Path

from crewai import Agent, Crew, Process, Task
from crewai.knowledge.source.text_file_knowledge_source import TextFileKnowledgeSource
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import EXASearchTool, ScrapeWebsiteTool

from parallel_deep_research.guardrails.guardrails import write_report_guardrail
from parallel_deep_research.tools.chart_generator_tool import ChartGeneratorTool
from parallel_deep_research.utils import get_exa_api_key

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_USER_PREFERENCE_FILE = _PROJECT_ROOT / "knowledge" / "user_preference.txt"


def _exa_search_tool() -> EXASearchTool:
    base_url = (os.getenv("EXA_BASE_URL") or "").strip()
    if base_url:
        return EXASearchTool(base_url=base_url)
    return EXASearchTool()


@CrewBase
class ParallelDeepResearchCrew:
    """Orchestrates planning, parallel research, validation, and reporting."""

    @agent
    def research_planner(self) -> Agent:
        return Agent(
            config=self.agents_config["research_planner"],
            llm="gpt-4o-mini",
            verbose=True,
        )

    @agent
    def topic_researcher(self) -> Agent:
        return Agent(
            config=self.agents_config["topic_researcher"],
            tools=[_exa_search_tool(), ScrapeWebsiteTool()],
            llm="gpt-4o-mini",
            verbose=True,
            max_rpm=150,
            max_iter=15,
        )

    @agent
    def fact_checker(self) -> Agent:
        return Agent(
            config=self.agents_config["fact_checker"],
            tools=[_exa_search_tool(), ScrapeWebsiteTool()],
            llm="gpt-4o-mini",
            verbose=True,
            max_rpm=150,
            max_iter=15,
        )

    @agent
    def report_writer(self) -> Agent:
        return Agent(
            config=self.agents_config["report_writer"],
            llm="gpt-4o-mini",
            tools=[ChartGeneratorTool()],
            verbose=True,
            max_rpm=150,
            max_iter=15,
        )

    @task
    def create_research_plan(self) -> Task:
        return Task(config=self.tasks_config["create_research_plan"])

    @task
    def research_main_topics(self) -> Task:
        return Task(
            config=self.tasks_config["research_main_topics"],
            async_execution=True,
        )

    @task
    def research_secondary_topics(self) -> Task:
        return Task(
            config=self.tasks_config["research_secondary_topics"],
            async_execution=True,
        )

    @task
    def validate_main_topics(self) -> Task:
        return Task(config=self.tasks_config["validate_main_topics"])

    @task
    def validate_secondary_topics(self) -> Task:
        return Task(config=self.tasks_config["validate_secondary_topics"])

    @task
    def write_final_report(self) -> Task:
        return Task(
            config=self.tasks_config["write_final_report"],
            guardrails=[write_report_guardrail],
            markdown_output=True,
            output_file="final_report.md",
        )

    @crew
    def crew(self) -> Crew:
        os.environ["EXA_API_KEY"] = get_exa_api_key()
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            memory=True,
            process=Process.sequential,
            tracing=False,
            verbose=True,
            knowledge_sources=[
                TextFileKnowledgeSource(file_paths=[_USER_PREFERENCE_FILE])
            ],
        )
