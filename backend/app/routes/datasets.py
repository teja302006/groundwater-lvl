import io

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Dataset
from app.schemas import (
    DatasetCreate,
    DatasetOut,
    DatasetSummary,
    DatasetUpdate,
    MeasurementCreate,
    MeasurementOut,
    MeasurementUpdate,
    UploadResponse,
)
from app.services import groundwater
from app.services.uploads import parse_dataframe
from app.utils.errors import ValidationError

router = APIRouter(prefix="/datasets", tags=["datasets"])


def _dataset_out(dataset: Dataset) -> DatasetOut:
    dataset.measurement_count = len(dataset.measurements)
    return dataset


@router.post("/sample", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
def create_sample_dataset(db: Session = Depends(get_db)) -> DatasetOut:
    return _dataset_out(groundwater.load_sample_dataset(db))


@router.post("", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
def create_dataset(payload: DatasetCreate, db: Session = Depends(get_db)) -> DatasetOut:
    return _dataset_out(groundwater.create_dataset(db, payload))


@router.get("", response_model=list[DatasetSummary])
def list_datasets(db: Session = Depends(get_db)) -> list[DatasetSummary]:
    return groundwater.list_datasets(db)


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)) -> DatasetOut:
    return _dataset_out(groundwater.get_dataset(db, dataset_id))


@router.patch("/{dataset_id}", response_model=DatasetOut)
def update_dataset(dataset_id: int, payload: DatasetUpdate, db: Session = Depends(get_db)) -> DatasetOut:
    return _dataset_out(groundwater.update_dataset(db, dataset_id, payload))


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(dataset_id: int, db: Session = Depends(get_db)) -> None:
    groundwater.delete_dataset(db, dataset_id)


@router.get("/{dataset_id}/measurements", response_model=list[MeasurementOut])
def list_measurements(dataset_id: int, db: Session = Depends(get_db)) -> list[MeasurementOut]:
    dataset = groundwater.get_dataset(db, dataset_id)
    return sorted(dataset.measurements, key=lambda item: item.time_position)


@router.post("/{dataset_id}/measurements", response_model=MeasurementOut, status_code=status.HTTP_201_CREATED)
def add_measurement(dataset_id: int, payload: MeasurementCreate, db: Session = Depends(get_db)) -> MeasurementOut:
    return groundwater.add_measurement(db, dataset_id, payload)


@router.patch("/measurements/{measurement_id}", response_model=MeasurementOut)
def update_measurement(
    measurement_id: int, payload: MeasurementUpdate, db: Session = Depends(get_db)
) -> MeasurementOut:
    return groundwater.update_measurement(db, measurement_id, payload)


@router.delete("/measurements/{measurement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_measurement(measurement_id: int, db: Session = Depends(get_db)) -> None:
    groundwater.delete_measurement(db, measurement_id)


@router.get("/{dataset_id}/download/csv")
def download_dataset_csv(dataset_id: int, db: Session = Depends(get_db)) -> Response:
    dataset = groundwater.get_dataset(db, dataset_id)
    frame = pd.DataFrame(
        [
            {
                "date_time": item.date_time or "",
                "time_position": item.time_position,
                "level": item.level,
                "unit": item.unit,
                "location": item.location or "",
            }
            for item in sorted(dataset.measurements, key=lambda item: item.time_position)
        ],
        columns=["date_time", "time_position", "level", "unit", "location"],
    )
    output = io.StringIO()
    frame.to_csv(output, index=False)
    safe_name = "".join(char for char in dataset.name if char.isalnum() or char in "-_").strip() or "dataset"
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.csv"'},
    )


upload_router = APIRouter(prefix="/upload", tags=["uploads"])


def _handle_upload(file: UploadFile, name: str | None, unit: str | None, db: Session, kind: str) -> UploadResponse:
    if not file.filename:
        raise ValidationError("No file was provided.")
    extension = file.filename.lower().rsplit(".", 1)[-1]
    allowed = {"csv"} if kind == "csv" else {"xlsx", "xlsm", "xls"}
    if extension not in allowed:
        raise ValidationError(
            f"Unsupported file type '.{extension}'. Upload a {'CSV' if kind == 'csv' else 'Excel (.xlsx/.xls)'} file."
        )
    try:
        frame = pd.read_csv(file.file) if kind == "csv" else pd.read_excel(file.file)
    except Exception as exc:
        raise ValidationError(f"Could not read '{file.filename}': {exc}") from exc
    finally:
        file.file.close()

    records, warnings = parse_dataframe(frame, file.filename)
    payload = DatasetCreate(
        name=(name or file.filename.rsplit(".", 1)[0]).strip()[:200] or "Uploaded Dataset",
        description=f"Imported from {file.filename}",
        unit=unit or "metres",
        measurements=[MeasurementCreate(**record) for record in records],
    )
    dataset = groundwater.create_dataset(db, payload)
    dataset.measurement_count = len(dataset.measurements)
    return UploadResponse(
        dataset=dataset,
        rows_imported=len(records),
        warnings=warnings,
        source_filename=file.filename,
    )


@upload_router.post("/csv", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
def upload_csv(
    file: UploadFile = File(...),
    name: str | None = Form(None),
    unit: str | None = Form(None),
    db: Session = Depends(get_db),
) -> UploadResponse:
    return _handle_upload(file, name, unit, db, "csv")


@upload_router.post("/excel", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
def upload_excel(
    file: UploadFile = File(...),
    name: str | None = Form(None),
    unit: str | None = Form(None),
    db: Session = Depends(get_db),
) -> UploadResponse:
    return _handle_upload(file, name, unit, db, "excel")
