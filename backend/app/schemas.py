import math
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _finite_number(value: float, field_name: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"'{field_name}' must be a finite numeric value.")
    return number


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MeasurementBase(BaseModel):
    time_position: float = Field(description="Time position in days (may be unequal intervals)")
    date_time: str | None = None
    level: float = Field(description="Groundwater level")
    unit: str = "metres"
    location: str | None = None

    @field_validator("time_position", "level")
    @classmethod
    def validate_finite(cls, value: float, info) -> float:
        return _finite_number(value, info.field_name)


class MeasurementCreate(MeasurementBase):
    pass


class MeasurementUpdate(BaseModel):
    time_position: float | None = None
    date_time: str | None = None
    level: float | None = None
    unit: str | None = None
    location: str | None = None


class MeasurementOut(ORMModel, MeasurementBase):
    id: int
    dataset_id: int
    created_at: datetime
    updated_at: datetime


class DatasetBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    unit: str = "metres"
    location: str | None = None
    is_sample: bool = False


class DatasetCreate(DatasetBase):
    measurements: list[MeasurementCreate] = Field(default_factory=list)


class DatasetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    unit: str | None = None
    location: str | None = None
    is_sample: bool | None = None


class DatasetOut(ORMModel, DatasetBase):
    id: int
    created_at: datetime
    updated_at: datetime
    measurement_count: int = 0
    measurements: list[MeasurementOut] = Field(default_factory=list)


class DatasetSummary(ORMModel):
    id: int
    name: str
    unit: str
    location: str | None = None
    is_sample: bool
    measurement_count: int = 0
    created_at: datetime


class UploadResponse(BaseModel):
    dataset: DatasetOut
    rows_imported: int
    warnings: list[str] = Field(default_factory=list)
    source_filename: str


class DatasetPoints(BaseModel):
    time_position: float
    level: float


class InterpolationRequest(BaseModel):
    dataset_id: int | None = None
    measurements: list[MeasurementCreate] | None = None
    x: float
    allow_extrapolation: bool = False

    @field_validator("x")
    @classmethod
    def validate_x(cls, value: float) -> float:
        return _finite_number(value, "x")


class InterpolationBaseResult(BaseModel):
    method: str
    calculation_id: int | None = None
    x: float
    estimate: float
    classification: str
    x_min: float
    x_max: float
    point_count: int
    equation: str
    expanded_equation: str
    steps: list[dict[str, Any]]
    terms: list[dict[str, Any]]
    warnings: list[str] = Field(default_factory=list)


class NewtonResult(InterpolationBaseResult):
    coefficients: list[float]
    divided_difference_table: list[list[float | None]]
    table_headers: list[str]


class LagrangeResult(InterpolationBaseResult):
    basis_functions: list[dict[str, Any]]


class EstimationRequest(BaseModel):
    dataset_id: int
    x: float
    date_time: str | None = None
    method: Literal["newton", "lagrange", "both"] = "both"
    allow_extrapolation: bool = False

    @field_validator("x")
    @classmethod
    def validate_x(cls, value: float) -> float:
        return _finite_number(value, "x")


class EstimationResponse(BaseModel):
    calculation_id: int | None = None
    calculation_ids: list[int] = Field(default_factory=list)
    dataset_id: int
    dataset_name: str
    x: float
    date_time: str | None = None
    classification: str
    results: dict[str, InterpolationBaseResult]
    comparison_note: str
    saved: bool = False


class ErrorMetricsRequest(BaseModel):
    actual: list[float]
    predicted: list[float]

    @field_validator("actual", "predicted")
    @classmethod
    def validate_finite_lists(cls, values: list[float], info) -> list[float]:
        return [_finite_number(value, f"{info.field_name}[{index}]") for index, value in enumerate(values)]


class ErrorMetricsResponse(BaseModel):
    mae: float
    mse: float
    rmse: float
    n: int
    errors: list[float]


class ComparisonRequest(BaseModel):
    dataset_id: int
    tolerance: float | None = None
    max_validation_points: int | None = None
    efficiency_repetitions: int | None = None

    @field_validator("tolerance")
    @classmethod
    def validate_tolerance(cls, value: float | None) -> float | None:
        if value is None:
            return None
        number = _finite_number(value, "tolerance")
        if number <= 0:
            raise ValueError("'tolerance' must be positive.")
        return number

    @field_validator("efficiency_repetitions")
    @classmethod
    def validate_repetitions(cls, value: int | None) -> int | None:
        if value is None:
            return None
        if value < 5 or value > 200:
            raise ValueError("'efficiency_repetitions' must be between 5 and 200.")
        return value


class PredictionRow(BaseModel):
    x: float
    date_time: str | None = None
    actual: float
    newton_predicted: float
    lagrange_predicted: float
    newton_error: float
    lagrange_error: float


class EfficiencyTimings(BaseModel):
    initial_construction_ms: float
    add_measurement_ms: float
    update_polynomial_ms: float


class EfficiencyCounts(BaseModel):
    initial: int
    incremental: int
    total: int


class EfficiencyMethod(BaseModel):
    timings: EfficiencyTimings
    divided_difference_calculations: EfficiencyCounts
    polynomial_reconstruction_operations: EfficiencyCounts


class EfficiencyExperiment(BaseModel):
    available: bool
    reason: str | None = None
    base_point_count: int
    added_point: dict[str, Any] | None = None
    repetitions: int
    methods: dict[str, EfficiencyMethod]
    median_total_update_ms: dict[str, float]
    computationally_preferred_method: str
    computationally_preferred_label: str
    computational_statement: str
    computational_explanation: str
    equivalence_check: dict[str, Any] | None = None


class ComparisonResponse(BaseModel):
    comparison_id: int
    dataset_id: int
    dataset_name: str
    validation_points: list[float]
    predictions: list[PredictionRow]
    metrics: dict[str, dict[str, float]]
    execution_time_ms: dict[str, float]
    winner: str
    winner_label: str
    explanation: str
    tolerance: float
    equivalence_note: str
    accuracy_winner: str
    accuracy_statement: str
    computationally_preferred_method: str
    computationally_preferred_label: str
    computational_statement: str
    computational_explanation: str
    efficiency: EfficiencyExperiment
    math_explanation: str
    chart_data: dict[str, Any]
    accuracy_display: str = ""
    criteria_comparison: list[dict[str, Any]] = Field(default_factory=list)
    project_verdict: dict[str, Any] = Field(default_factory=dict)
    scaling_experiment: dict[str, Any] = Field(default_factory=dict)
    stability_experiment: dict[str, Any] = Field(default_factory=dict)
    final_conclusion: str = ""
    created_at: datetime


class ChartSeries(BaseModel):
    name: str
    points: list[dict[str, float]]


class ChartDataResponse(BaseModel):
    dataset_id: int
    dataset_name: str
    unit: str
    actual: list[dict[str, Any]]
    curves: list[ChartSeries]
    estimated_point: dict[str, Any] | None = None
    error_metrics: list[dict[str, Any]] = Field(default_factory=list)
    actual_vs_predicted: list[dict[str, Any]] = Field(default_factory=list)
    validation_strategy: str | None = None


class HistoryItem(BaseModel):
    id: int
    kind: Literal["calculation", "comparison"]
    created_at: datetime
    dataset_id: int
    dataset_name: str
    method: str
    estimation_point: float | None = None
    estimated_result: float | None = None
    comparison_result: str | None = None


class HistoryDetail(BaseModel):
    item: HistoryItem
    data: dict[str, Any]


class DashboardStats(BaseModel):
    total_records: int
    total_datasets: int
    total_calculations: int
    total_comparisons: int
    average_level: float | None
    latest_measurement: dict[str, Any] | None
    trend: list[dict[str, Any]]
    recent_history: list[HistoryItem]


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    database: str
    timestamp: datetime
