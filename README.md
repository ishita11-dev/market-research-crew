# 📊 Multi-Agent Market Research & Briefing System

A collaborative two-agent AI workflow that automates live web market research and synthesizes structured executive briefings in JSON and Markdown formats.

## 🏗️ Architecture & Workflow
```text
Topic Input ──▶ [Senior Market Researcher] (Tavily Live Search + max_iter Guardrail)
                         │
                         ▼
                [Lead Business Analyst] (No External Tools -> Grounded Synthesis)
                         │
                         ▼
            [Pydantic Schema & Validation Guardrail]
                         │
                         ▼
         Structured JSON + Executive Markdown Report

🛠️ Tech Stack
Agent Orchestration: CrewAI (Process.sequential)

Schema & Guardrails: Pydantic BaseModel & custom task validation callbacks

Live Web Retrieval: Tavily Search API

LLM Engine: Google Gemini (gemini-3.5-flash-lite)

Frontend UI: Streamlit

🛡️ Key Engineering Features
Separation of Concerns: The Researcher Agent handles live web queries while the Analyst Agent operates without external tools to prevent hallucinated URLs.

Execution Guardrails: Explicit max_iter caps and allow_delegation=False prevent infinite agent reasoning loops.

Deterministic Outputs: Enforces strict JSON schema validation via output_pydantic before exporting .json and .md briefings with execution timing benchmarks.

🚀 Run Locally
Install dependencies:

Bash
pip install -r requirements.txt
Create a .env file in the root directory:

Code snippet
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
Launch the app:

Bash
streamlit run app.py
