#!/usr/bin/env python
"""CLI entrypoint for the parallel deep research crew."""

import sys
import warnings
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

from parallel_deep_research.crew import ParallelDeepResearchCrew


def run():
    """Execute a full research run with the configured inputs."""
    inputs = {
        "user_query": (
            "Research: (1) Sustainable urban water recycling trends in mid-sized cities, "
            "and (2) secondary context on regulatory frameworks in two example regions."
        )
    }
    ParallelDeepResearchCrew().crew().kickoff(inputs=inputs)


def train():
    """Train the crew for a given number of iterations."""
    inputs = {"user_query": "sample_value"}
    try:
        ParallelDeepResearchCrew().crew().train(
            n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs
        )
    except Exception as e:
        raise RuntimeError(f"An error occurred while training the crew: {e}") from e


def replay():
    """Replay crew execution from a specific task."""
    try:
        ParallelDeepResearchCrew().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise RuntimeError(f"An error occurred while replaying the crew: {e}") from e


def test():
    """Test crew execution and return results."""
    inputs = {"user_query": "sample_value"}
    try:
        ParallelDeepResearchCrew().crew().test(
            n_iterations=int(sys.argv[1]),
            openai_model_name=sys.argv[2],
            inputs=inputs,
        )
    except Exception as e:
        raise RuntimeError(f"An error occurred while testing the crew: {e}") from e


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: main.py <command> [<args>]")
        sys.exit(1)

    command = sys.argv[1]
    if command == "run":
        run()
    elif command == "train":
        train()
    elif command == "replay":
        replay()
    elif command == "test":
        test()
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
