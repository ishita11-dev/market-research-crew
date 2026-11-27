import os
import json
import time
from typing import Tuple, Any
import streamlit as st
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from crewai import Agent, Task, Crew, Process, LLM
from crewai_tools import TavilySearchTool

# Load API keys from .env file
load_dotenv()

st.set_page_config(page_title="Multi-Agent Market Research", page_icon="📊", layout="wide")
st.title("📊 Multi-Agent Market Research & Briefing System")
st.caption("Powered by CrewAI, Gemini, Tavily Live Search & Pydantic Guardrails")

# 1. Define Strict JSON Output Schema (Pydantic Guardrail)
class MarketBriefing(BaseModel):
    executive_summary: str = Field(description="Concise 3-sentence executive summary of the market.")
    key_trends: list[str] = Field(description="Top 3 to 5 current market trends backed by search findings.")
    competitor_landscape: list[str] = Field(description="Key companies/players and their main differentiators.")
    risk_factors: list[str] = Field(description="Primary market, technical, or regulatory risks.")
    sources: list[str] = Field(description="List of verified source URLs gathered during research.")

# 2. Validation Guardrail to Reject Empty/Malformed Outputs
def validate_briefing(result) -> Tuple[bool, Any]:
    try:
        data = result.pydantic if hasattr(result, "pydantic") and result.pydantic else None
        if not data or len(data.key_trends) == 0:
            return (False, "Output missing required market trends. Regenerate with structured findings.")
        return (True, result)
    except Exception as e:
        return (False, f"Validation failed: {str(e)}")

# 3. Core Multi-Agent Pipeline
def run_research_crew(topic: str):
    start_time = time.perf_counter()

    # Configure Gemini LLM (using the working 3.5-flash-lite model)
    gemini_llm = LLM(
        model="gemini/gemini-3.5-flash-lite",
        api_key=os.getenv("GEMINI_API_KEY"),
        temperature=0.2
    )

    # Live Web Search Tool for Researcher Only
    search_tool = TavilySearchTool(max_results=5)

    # Agent 1: Senior Market Researcher (Equipped with Web Search + Loop Guardrails)
    researcher = Agent(
        role="Senior Market Researcher",
        goal=f"Gather accurate, up-to-date market data, competitors, and trends on: {topic}",
        backstory="You are a meticulous market intelligence specialist who gathers verified facts and URLs from live web sources.",
        tools=[search_tool],
        llm=gemini_llm,
        max_iter=4,               # Guardrail: prevents infinite search loops
        allow_delegation=False,   # Guardrail: keeps workflow linear
        verbose=True
    )

    # Agent 2: Lead Business Analyst (No external tools -> prevents hallucinated links)
    analyst = Agent(
        role="Lead Business Analyst",
        goal="Synthesize raw research findings into a structured executive briefing.",
        backstory="You are a strategic business analyst who turns raw research notes into clean, structured executive reports.",
        tools=[],
        llm=gemini_llm,
        max_iter=3,
        allow_delegation=False,
        verbose=True
    )

    # Task 1: Live Web Research
    research_task = Task(
        description=(
            f"Search the web for the latest market landscape, key players, growth drivers, and risks regarding '{topic}'. "
            "Collect concrete facts and include the exact source URLs."
        ),
        expected_output="Detailed research notes with verified facts, competitor names, and source URLs.",
        agent=researcher
    )

    # Task 2: Structured Briefing Synthesis (Enforced via Pydantic + Guardrail)
    analysis_task = Task(
        description=(
            f"Using ONLY the researcher's findings on '{topic}', produce a structured executive market briefing. "
            "Do not invent URLs or facts not present in the research context."
        ),
        expected_output="A structured MarketBriefing object containing executive summary, trends, competitors, risks, and sources.",
        agent=analyst,
        output_pydantic=MarketBriefing,
        guardrail=validate_briefing
    )

    # Assemble & Execute Sequential Crew
    crew = Crew(
        agents=[researcher, analyst],
        tasks=[research_task, analysis_task],
        process=Process.sequential,
        verbose=True
    )

    crew_output = crew.kickoff()
    elapsed_seconds = round(time.perf_counter() - start_time, 2)

    # Extract structured Pydantic dictionary
    briefing_data = crew_output.pydantic.model_dump()

    # Save JSON and Markdown artifacts locally
    os.makedirs("outputs", exist_ok=True)
    safe_name = "".join(c if c.isalnum() else "_" for c in topic.lower())[:30]

    json_path = f"outputs/{safe_name}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(briefing_data, f, indent=2)

    md_content = f"""# Market Briefing: {topic}
*Generated in {elapsed_seconds} seconds by Multi-Agent Research Crew*

## Executive Summary
{briefing_data['executive_summary']}

## Key Market Trends
""" + "\n".join(f"- {t}" for t in briefing_data["key_trends"]) + """

## Competitor Landscape
""" + "\n".join(f"- {c}" for c in briefing_data["competitor_landscape"]) + """

## Risk Factors
""" + "\n".join(f"- {r}" for r in briefing_data["risk_factors"]) + """

## Verified Sources
""" + "\n".join(f"- {s}" for s in briefing_data["sources"])

    md_path = f"outputs/{safe_name}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    return briefing_data, md_content, elapsed_seconds, json_path, md_path

# 4. Streamlit User Interface
topic_input = st.text_input(
    "Enter a market, industry, or technology topic to research:",
    placeholder="e.g., AI Code Assistants Market 2026"
)

if st.button("Generate Market Briefing", type="primary"):
    if not os.getenv("GEMINI_API_KEY") or not os.getenv("TAVILY_API_KEY"):
        st.error("Missing API keys! Make sure GEMINI_API_KEY and TAVILY_API_KEY are saved in your .env file.")
    elif not topic_input.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Researcher Agent is searching the web & Analyst Agent is synthesizing your report..."):
            try:
                data, md_report, duration, json_file, md_file = run_research_crew(topic_input.strip())
                st.success(f"Briefing generated in {duration} seconds! Saved to `{json_file}` and `{md_file}`.")

                tab1, tab2 = st.tabs(["📄 Executive Report (Markdown)", "🔧 Structured Output (JSON)"])
                with tab1:
                    st.markdown(md_report)
                with tab2:
                    st.json(data)
            except Exception as e:
                st.error(f"Agent workflow encountered an error: {e}")