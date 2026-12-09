from datetime import datetime, timezone

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    unit: Mapped[str] = mapped_column(String(50), nullable=False, default="metres")
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(nullable=False, default=utcnow, onupdate=utcnow)

    measurements: Mapped[list["GroundwaterMeasurement"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan", order_by="GroundwaterMeasurement.time_position"
    )
    calculations: Mapped[list["InterpolationCalculation"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    comparisons: Mapped[list["ComparisonResult"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class GroundwaterMeasurement(Base):
    __tablename__ = "groundwater_measurements"
    __table_args__ = ({"sqlite_autoincrement": True},)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    time_position: Mapped[float] = mapped_column(Float, nullable=False)
    date_time: Mapped[str | None] = mapped_column(String(100), nullable=True)
    level: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False, default="metres")
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(nullable=False, default=utcnow, onupdate=utcnow)

    dataset: Mapped[Dataset] = relationship(back_populates="measurements")


class InterpolationCalculation(Base):
    __tablename__ = "interpolation_calculations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    method: Mapped[str] = mapped_column(String(20), nullable=False)
    estimation_point: Mapped[float] = mapped_column(Float, nullable=False)
    estimation_label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    estimated_level: Mapped[float] = mapped_column(Float, nullable=False)
    calculation_type: Mapped[str] = mapped_column(String(20), nullable=False, default="interpolation")
    equation: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_snapshot_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    dataset: Mapped[Dataset] = relationship(back_populates="calculations")


class ComparisonResult(Base):
    __tablename__ = "comparison_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    newton_mae: Mapped[float] = mapped_column(Float, nullable=False)
    lagrange_mae: Mapped[float] = mapped_column(Float, nullable=False)
    newton_mse: Mapped[float] = mapped_column(Float, nullable=False)
    lagrange_mse: Mapped[float] = mapped_column(Float, nullable=False)
    newton_rmse: Mapped[float] = mapped_column(Float, nullable=False)
    lagrange_rmse: Mapped[float] = mapped_column(Float, nullable=False)
    newton_time_ms: Mapped[float] = mapped_column(Float, nullable=False)
    lagrange_time_ms: Mapped[float] = mapped_column(Float, nullable=False)
    winner: Mapped[str] = mapped_column(String(20), nullable=False)
    tolerance: Mapped[float] = mapped_column(Float, nullable=False)
    validation_points_json: Mapped[str] = mapped_column(Text, nullable=False)
    predictions_json: Mapped[str] = mapped_column(Text, nullable=False)
    chart_data_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_snapshot_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    dataset: Mapped[Dataset] = relationship(back_populates="comparisons")
