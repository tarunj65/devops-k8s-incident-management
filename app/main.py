from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.incidents import router as incident_router
from app.core.database import get_db
from prometheus_fastapi_instrumentator import Instrumentator
app = FastAPI(title="Incident Management API",
              version="1.0.0",
              description="Incident Management REST API for DevOps Kubernetes Project"
              )

app.include_router(incident_router)

Instrumentator(
    should_group_status_codes=True,
    should_ignore_untemplated=True,
    should_instrument_requests_inprogress=True,
    excluded_handlers=[
        "/metrics",
        "/health/live",
        "/health/ready",
        "/docs",
        "/openapi.json"
    ]
).instrument(app).expose(
    app,
    endpoint="/metrics",
    include_in_schema=False
)

@app.get("/")
def root():
    return {
            "application":"Incident Management API",
            "status":"running"
            }


@app.get("/health/live")
def liveness():
    return {"status":"alive"}


@app.get("/health/ready")
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status":"ready"}

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )
