from pathlib import Path
from typing import List
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, record_audit_log, require_roles
from app.api.v1.experiments import get_experiment_detail
from app.db.session import get_db
from app.models.analytics import Report
from app.models.auth import User
from app.models.experiment import Experiment
from app.reports import REPORTS_DIR, generate_experiment_csv, generate_experiment_pdf

router = APIRouter(prefix="/reports", tags=["Research Reports"])


class ReportGenerateRequest(BaseModel):
    experiment_id: uuid.UUID
    report_format: str = Field("pdf", pattern="^(pdf|csv)$")
    title: str | None = Field(None, max_length=255)


class ReportOut(BaseModel):
    id: uuid.UUID
    experiment_id: uuid.UUID
    title: str
    report_format: str
    file_size_bytes: int
    created_at: str


@router.get("", response_model=List[ReportOut])
def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    role_name = current_user.role.name if current_user.role else ""
    stmt = (
        select(Report)
        .join(Experiment, Report.experiment_id == Experiment.id)
        .order_by(Report.created_at.desc())
    )
    if role_name != "admin":
        stmt = stmt.where(Experiment.owner_id == current_user.id)
    rows = db.scalars(stmt).all()
    return [
        ReportOut(
            id=r.id,
            experiment_id=r.experiment_id,
            title=r.title,
            report_format=r.report_format,
            file_size_bytes=r.file_size_bytes,
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


@router.post("/generate", response_model=ReportOut)
def generate_report(
    payload: ReportGenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "researcher")),
):
    detail_model = get_experiment_detail(payload.experiment_id, db=db, current_user=current_user)
    detail = detail_model.model_dump(mode="json")

    report_id = uuid.uuid4()
    ext = payload.report_format.lower()
    out_path = REPORTS_DIR / f"cbham_report_{report_id}.{ext}"

    if ext == "csv":
        size = generate_experiment_csv(detail, out_path)
    else:
        size = generate_experiment_pdf(detail, out_path)

    report = Report(
        id=report_id,
        experiment_id=payload.experiment_id,
        generated_by_id=current_user.id,
        title=payload.title or f"CBHAM Audit Report - {detail['title']}",
        report_format=ext,
        file_path=str(out_path),
        file_size_bytes=size,
        summary_snapshot={"metrics": detail.get("metrics", [])},
    )
    db.add(report)
    db.flush()

    record_audit_log(
        db,
        action="report.generate",
        resource_type="report",
        resource_id=str(report.id),
        user_id=current_user.id,
        request=request,
        details={"format": ext, "experiment_id": str(payload.experiment_id)},
    )
    return ReportOut(
        id=report.id,
        experiment_id=report.experiment_id,
        title=report.title,
        report_format=report.report_format,
        file_size_bytes=report.file_size_bytes,
        created_at=report.created_at.isoformat(),
    )


def _verify_report_access(db: Session, report: Report, user: User) -> None:
    role_name = user.role.name if user.role else ""
    if role_name == "admin":
        return
    exp = db.scalar(select(Experiment).where(Experiment.id == report.experiment_id))
    if not exp or exp.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Forbidden report access.")


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.scalar(select(Report).where(Report.id == report_id))
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    _verify_report_access(db, report, current_user)
    return ReportOut(
        id=report.id,
        experiment_id=report.experiment_id,
        title=report.title,
        report_format=report.report_format,
        file_size_bytes=report.file_size_bytes,
        created_at=report.created_at.isoformat(),
    )


@router.get("/{report_id}/download")
def download_report(
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.scalar(select(Report).where(Report.id == report_id))
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    _verify_report_access(db, report, current_user)
    path = Path(report.file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report artifact file not found on disk.")
    media_type = "text/csv" if report.report_format == "csv" else "application/pdf"
    return FileResponse(path=str(path), media_type=media_type, filename=path.name)
