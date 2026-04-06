import json
import os
from datetime import datetime
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from crewai import LLM
from crewai.tools import BaseTool

os.environ["MPLBACKEND"] = "Agg"
matplotlib.use("agg")

_PLOTS_DIR = Path(__file__).resolve().parent.parent.parent / "plots"


class ChartGeneratorTool(BaseTool):
    name: str = "Create custom plots"
    description: str = (
        "This a tool for automatically creating custom plots based on a research result. "
        "This tools automatically generates the plots from a text input, which should have fact checked information. "
        "Pass the full validated information gathered so far as a string."
    )

    def _run(self, research: str) -> str:
        try:
            extraction_prompt = f"""
            You are an expert data visualization assistant. Analyze the provided research text and identify meaningful, insightful charts that can be created to visualize quantifiable data supporting the research's key insights and findings. Only suggest charts for data that includes numerical values, measurable trends, comparisons, or categorical distributions that can be effectively plotted.

            Focus on creating visualizations that highlight trends, comparisons, distributions, or relationships that add value to the research. Avoid suggesting charts for purely qualitative or non-quantifiable information.

            For each chart, provide a JSON object with:
              - "chart_type" (string: choose from "line" for trends over time/continuous, "bar" for comparisons, "histogram" for distributions, "scatter" for relationships, "pie" for proportions)
              - "x_axis" (string: variable name for x-axis, e.g., "year", "category")
              - "y_axis" (string: variable name for y-axis, e.g., "value", "count")
              - "color" (string: optional variable for color grouping/hue, or null if not applicable)
              - "Title" (string: descriptive, insightful title that explains what the chart shows)
              - "data" (dictionary: keys matching x_axis, y_axis, and color variables; values as lists of extracted numerical/categorical data from the research)

            Ensure data is accurately extracted and formatted as lists. If a variable has multiple series (e.g., for color), include all in the data dictionary.

            If no quantifiable data suitable for meaningful visualization is present in the research, return an empty array [].

            Text:
            {research}

            Example output (return valid JSON only):
            [
              {{"chart_type": "line", "x_axis": "year", "y_axis": "funding_amount", "color": "sector", "Title": "AI Research Funding Trends by Sector", "data": {{"year": [2020, 2021, 2022], "funding_amount": [2.5, 3.8, 5.2], "sector": ["Healthcare", "Finance", "Tech"]}}}},
              {{"chart_type": "bar", "x_axis": "tool_name", "y_axis": "adoption_rate", "color": null, "Title": "Market Adoption Rates of AI Tools", "data": {{"tool_name": ["ToolA", "ToolB", "ToolC"], "adoption_rate": [45, 67, 23]}}}}
            ]

            Return only the JSON array, no additional text or explanations.
            """

            model = os.getenv("CHART_LLM_MODEL", "gpt-4o-mini")
            llm = LLM(model=model)
            llm_response = llm.call([{"role": "user", "content": extraction_prompt}])

            llm_response = llm_response.strip()
            if llm_response.startswith("```json"):
                llm_response = llm_response[7:]
            if llm_response.endswith("```"):
                llm_response = llm_response[:-3]
            llm_response = llm_response.strip()

            charts_data = json.loads(llm_response)

            if not isinstance(charts_data, list) or len(charts_data) == 0:
                return "No information found in the research to visualize."

            plots_created = []
            _PLOTS_DIR.mkdir(parents=True, exist_ok=True)

            for i, chart_info in enumerate(charts_data):
                try:
                    chart_type = chart_info.get("chart_type", None)
                    if chart_type is None:
                        continue
                    chart_type = chart_type.lower()
                    x_axis = chart_info.get("x_axis", "x")
                    y_axis = chart_info.get("y_axis", "y")
                    title = chart_info.get("Title", f"Chart {i + 1}")
                    hue = chart_info.get("color", None)
                    data = chart_info.get("data", {})

                    df = pd.DataFrame(data)

                    if df.empty:
                        continue

                    plt.figure(figsize=(10, 6))

                    if chart_type == "line":
                        if hue and hue in df.columns:
                            sns.lineplot(
                                data=df, x=x_axis, y=y_axis, marker="o", hue=hue
                            )
                        else:
                            sns.lineplot(data=df, x=x_axis, y=y_axis, marker="o")
                    elif chart_type in ("bar", "column"):
                        if hue and hue in df.columns:
                            sns.barplot(data=df, x=x_axis, y=y_axis, hue=hue)
                        else:
                            sns.barplot(data=df, x=x_axis, y=y_axis)
                    elif chart_type == "histogram":
                        if hue and hue in df.columns:
                            sns.histplot(data=df, x=y_axis, hue=hue, multiple="stack")
                        else:
                            sns.histplot(data=df, x=y_axis)
                    elif chart_type == "scatter":
                        if hue and hue in df.columns:
                            sns.scatterplot(data=df, x=x_axis, y=y_axis, hue=hue)
                        else:
                            sns.scatterplot(data=df, x=x_axis, y=y_axis)
                    elif chart_type == "pie":
                        plt.pie(
                            df[y_axis],
                            labels=df[x_axis],
                            autopct="%1.1f%%",
                            startangle=90,
                        )
                        plt.title(title)
                        plt.axis("equal")

                    plt.title(title)
                    plt.xticks(rotation=45)
                    plt.tight_layout()

                    filename = (
                        _PLOTS_DIR
                        / f"plot_{i + 1}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                    )
                    plt.savefig(filename, dpi=300, bbox_inches="tight")
                    plt.close()

                    plots_created.append(str(filename))

                except Exception as e:
                    print(f"Error creating chart {i + 1}: {str(e)}")
                    continue

            if plots_created:
                return f"Successfully created {len(plots_created)} plots: {', '.join(plots_created)}"
            return "No plots could be created from the extracted data."

        except json.JSONDecodeError as e:
            return f"Error parsing LLM response as JSON: {str(e)}"
        except Exception as e:
            return f"Error generating smart plot: {str(e)}"
