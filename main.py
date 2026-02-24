import os
import uuid
import asyncio
from datetime import datetime

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse

from crewai import Crew, Process
from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from task import verification_task, analysis_task, investment_analysis_task, risk_assessment_task
from database import init_db, save_analysis, get_analysis, get_all_analyses

app = FastAPI(title="Financial Document Analyzer", version="2.0.0")


@app.on_event("startup")
async def startup_event():
    init_db()


def run_crew(query: str, file_path: str) -> str:
    full_query = f"{query}\n\n[Document Path: {file_path}]"

    crew = Crew(
        agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
        tasks=[verification_task, analysis_task, investment_analysis_task, risk_assessment_task],
        process=Process.sequential,
        verbose=True
    )

    result = crew.kickoff({"query": full_query})
    return str(result)


@app.get("/")
async def root():
    return {
        "message": "Financial Document Analyzer is up and running",
        "endpoints": {
            "POST /analyze": "upload a pdf and get analysis back",
            "GET /analyses": "see all past analyses",
            "GET /analyses/{id}": "get one specific analysis by id"
        }
    }


@app.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    query: str = Form(default="Analyze this financial document for investment insights")
):
    if query is None or query.strip() == "":
        query = "Analyze this financial document for investment insights"

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="only pdf files are supported right now")

    file_id = str(uuid.uuid4())
    file_path = f"data/financial_document_{file_id}.pdf"

    try:
        os.makedirs("data", exist_ok=True)

        content = await file.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="the uploaded file is empty")

        with open(file_path, "wb") as f:
            f.write(content)

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, run_crew, query.strip(), file_path)

        analysis_id = save_analysis(
            analysis_id=file_id,
            filename=file.filename,
            query=query.strip(),
            result=response
        )

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "analysis_id": analysis_id,
                "query": query.strip(),
                "filename": file.filename,
                "analysis": response,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"something went wrong: {str(e)}")

    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass


@app.get("/analyses")
async def list_analyses():
    try:
        analyses = get_all_analyses()
        return {"status": "success", "count": len(analyses), "analyses": analyses}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"error fetching analyses: {str(e)}")


@app.get("/analyses/{analysis_id}")
async def get_one_analysis(analysis_id: str):
    try:
        result = get_analysis(analysis_id)
        if not result:
            raise HTTPException(status_code=404, detail="analysis not found")
        return {"status": "success", "analysis": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"error fetching analysis: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
