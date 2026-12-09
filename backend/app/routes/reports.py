from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.reports import generate_csv_report, generate_pdf_report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/pdf")
def pdf_report(
    dataset_id: int = Query(...),
    estimation_id: int | None = Query(None),
    comparison_id: int | None = Query(None),
    db: Session = Depends(get_db),
) -> Response:
    content = generate_pdf_report(db, dataset_id, estimation_id, comparison_id)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="groundwater_report_dataset_{dataset_id}.pdf"'},
    )


@router.get("/csv")
def csv_report(
    dataset_id: int = Query(...),
    estimation_id: int | None = Query(None),
    comparison_id: int | None = Query(None),
    db: Session = Depends(get_db),
) -> Response:
    content = generate_csv_report(db, dataset_id, estimation_id, comparison_id)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="groundwater_report_dataset_{dataset_id}.csv"'},
    )
