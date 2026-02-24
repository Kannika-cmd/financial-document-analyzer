import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "financial_analyzer",
    broker=REDIS_URL,
    backend=REDIS_URL
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_max_retries=3,
    task_default_retry_delay=60,
)


@celery_app.task(bind=True, name="run_analysis")
def run_analysis(self, query: str, file_path: str, analysis_id: str, filename: str):
    try:
        from agents import financial_analyst, verifier, investment_advisor, risk_assessor
        from task import verification_task, analysis_task, investment_analysis_task, risk_assessment_task
        from database import save_analysis, init_db
        from crewai import Crew, Process

        init_db()

        full_query = f"{query}\n\n[Document Path: {file_path}]"

        crew = Crew(
            agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
            tasks=[verification_task, analysis_task, investment_analysis_task, risk_assessment_task],
            process=Process.sequential,
            verbose=False
        )

        result = str(crew.kickoff({"query": full_query}))

        save_analysis(
            analysis_id=analysis_id,
            filename=filename,
            query=query,
            result=result
        )

        return {"status": "done", "analysis_id": analysis_id, "result": result}

    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)

    finally:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
