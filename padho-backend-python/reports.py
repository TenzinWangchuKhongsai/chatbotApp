"""
"Report a mistake": what readers send about a verse, a translation or an explanation.

Reports go to the database (local_reports.json on your own computer) and, if e-mail is set up, to EMAIL_USER.
Without either they are written to the server log, so none gets lost. The sender stays unknown.
"""

import logging
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from pydantic import BaseModel, Field
from pymongo.errors import PyMongoError

import database
from mailer import send_report
from rate_limiter import client_ip, report_limiter, REPORT_MAX, REPORT_WINDOW

log = logging.getLogger("padho.reports")
router = APIRouter(prefix="/api", tags=["Reports"])


class Report(BaseModel):
    kind: Literal["explanation", "translation", "context", "offensive", "other"]
    comment: str = Field(default="", max_length=1000)
    question: str = Field(default="", max_length=2000)
    perspective: str = Field(default="", max_length=40)
    language: str = Field(default="", max_length=20)
    verses: str = Field(default="", max_length=500)
    answer: str = Field(default="", max_length=6000)


def _keep(report: dict) -> None:
    kept = False
    if database.reports_collection is not None:
        try:
            database.reports_collection.insert_one(dict(report))
            kept = True
        except (PyMongoError, OSError):
            pass
    try:
        kept = send_report(report) or kept
    except Exception as e:
        log.warning("The report could not be e-mailed: %s", type(e).__name__)
    if not kept:
        log.warning("A reader reports: %s", report)


@router.post("/report")
def report(report: Report, request: Request, tasks: BackgroundTasks):
    if not report_limiter.is_allowed(f"ip:{client_ip(request)}", REPORT_WINDOW, REPORT_MAX):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many reports at once. Please try again later.")
    tasks.add_task(_keep, {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")} | report.model_dump())
    return {"status": "ok"}
