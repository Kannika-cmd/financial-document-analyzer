# Financial Document Analyzer

This is my solution to the VWO GenAI debug assignment. The original codebase had a bunch of bugs across the files and I went through everything carefully, fixed what was broken, improved the prompts, and also added database storage and a celery worker as bonus features.

---

## What I found and fixed

Going through the code I found two types of issues as mentioned in the assignment - actual code bugs that would crash the app and prompt issues where the agents were basically told to make things up.

### Code bugs

**tools.py**

The first thing I noticed was the import at the top - `from crewai_tools import tools` doesnt work, tools is not a module you import from crewai_tools. Fixed it to `from crewai_tools import SerperDevTool`.

Then inside the `read_data_tool` method it was trying to use a class called `Pdf` which doesnt exist anywhere in the project or its dependencies. I replaced it with `PyPDFLoader` from langchain_community which is the right way to load pdfs. Also had to add the import for it at the top.

All three tool methods (read_data_tool, analyze_investment_tool, create_risk_assessment_tool) were defined as async. CrewAI tools need to be regular synchronous functions, async ones either get silently skipped or throw errors at runtime. Removed async from all of them.

The read_data_tool was also missing the @tool decorator entirely. Without that crewai has no way to register the function as a tool that agents can actually call. Added `@staticmethod @tool("Financial Document Reader")` to fix it.

**agents.py**

The import was wrong - `from crewai.agents import Agent` doesnt work, Agent lives directly in crewai. Changed to `from crewai import Agent, LLM`.

Biggest crash bug was `llm = llm` on line 12. This is just assigning an undefined variable to itself which throws a NameError immediately when the module loads. I initialized the LLM properly using crewai's LLM class pulling the api key and model from environment variables.

One of the agent definitions had `tool=[...]` instead of `tools=[...]`. The wrong parameter name means it gets silently ignored and the agent ends up with no tools at all.

All four agents had `max_iter=1` which is way too low. An agent that needs to call a tool and then process the result needs at least 2 iterations minimum. Set it to 5 so agents can actually finish their work. Same issue with `max_rpm=1` being unnecessarily restrictive, bumped it to 10.

**main.py**

There was a naming conflict that would have caused a subtle but serious bug. The code imports `analyze_financial_document` from task.py and then defines a FastAPI route function with the exact same name. Python silently overwrites the import with the route function, so when the crew tries to run the task it gets the FastAPI handler function instead and crashes with a TypeError. Fixed by renaming the task variables to have a `_task` suffix.

The `run_crew` function accepted `file_path` as a parameter but never actually did anything with it or passed it to the crew. So the agents had no idea which file to read. I append the file path to the query so it gets passed into the crew context.

The crew was only set up with one agent and one task even though three more agents and tasks were defined. Fixed to include all four agents and all four tasks.

The null check for query had a logic issue - it was checking `query == ""` before `query is None`. If query is somehow None then calling `.strip()` on it would crash. Should always check for None first.

`reload=True` in the uvicorn.run call causes problems with multiprocessing and isnt meant for production. Removed it.

**task.py**

All the task descriptions and expected outputs were the big prompt problem. The descriptions were vague and actively encouraged the agents to make stuff up, use their imagination, include fake URLs, and contradict themselves. The expected outputs told agents to include made up financial websites and say contradictory things in the same response.

Also all four tasks were assigned to `financial_analyst` even though there were specialized agents for verification, investment advice, and risk assessment. Fixed each task to use the right agent.

Added context chaining between tasks so the downstream tasks (investment analysis, risk assessment) actually build on what the earlier tasks found rather than starting from scratch each time.

Rewrote all descriptions and expected outputs to be specific, structured, and grounded in the document data.

---

## Setup

Clone the repo and set up a virtual environment:

```
git clone https://github.com/Kannika-cmd/financial-document-analyzer.git
cd financial-document-analyzer
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Copy the env file and add your keys:

```
cp .env.example .env
```

Open .env and fill in your OPENAI_API_KEY. SERPER_API_KEY is optional (only needed if you want web search to work).

Run the server:

```
python main.py
```

or for development with auto reload:

```
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API will be at http://localhost:8000 and the swagger docs are at http://localhost:8000/docs

---

## How to use it

Upload a pdf and ask a question:

```
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@data/sample.pdf" \
  -F "query=What are the revenue trends and is this company profitable?"
```

Or just go to http://localhost:8000/docs and use the interactive UI to upload a file directly.

Get past analyses:

```
curl http://localhost:8000/analyses
curl http://localhost:8000/analyses/{analysis_id}
```

---

## API

**GET /**
Health check. Returns a message saying the API is running and lists the available endpoints.

**POST /analyze**

Parameters:
- file: the pdf to analyze (required)
- query: what you want to know about it (optional, defaults to a general analysis)

Returns:
```json
{
  "status": "success",
  "analysis_id": "some-uuid",
  "query": "your question",
  "filename": "your-file.pdf",
  "analysis": "the full analysis from all four agents",
  "timestamp": "2025-01-01T12:00:00"
}
```

**GET /analyses**
Returns a list of all past analyses with their ids, filenames, queries and timestamps.

**GET /analyses/{analysis_id}**
Returns the full details of one specific analysis including the complete result text.

---

## Bonus features I added

**Database storage**

Every analysis gets saved to a sqlite database automatically. You can retrieve any past analysis using the /analyses endpoints. No extra setup needed, sqlite is built into python. The db file lives at data/analyses.db.

**Celery worker for concurrent requests**

For handling multiple documents at the same time I set up a celery worker using redis as the broker. To use this:

Install and start redis:
```
brew install redis
brew services start redis
```

Start the worker:
```
celery -A worker worker --loglevel=info --concurrency=4
```

Add to your .env:
```
REDIS_URL=redis://localhost:6379/0
```

Failed tasks automatically retry up to 3 times with a 30 second gap between retries.

---

## Sample queries to try

```
What are the main revenue and profit trends in this report?
Is this company financially healthy enough to invest in?
What are the biggest risks facing this business based on the financials?
How has cash flow changed compared to the previous period?
Give me a summary of the key financial highlights from this quarter
```
