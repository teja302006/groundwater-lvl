import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import ComparisonResult, Dataset, InterpolationCalculation
from app.services.lagrange import lagrange_basis
from app.services.newton import divided_difference_table, evaluate_newton
from app.utils.errors import NotFoundError
from app.utils.math_helpers import dump_json, format_number, load_json, prepare_points

PRIMARY = "#2563eb"
CYAN = "#06b6d4"
ORANGE = "#f97316"
DARK = "#0f172a"


def _latest_estimation(db, dataset_id: int, requested_id: int | None) -> InterpolationCalculation | None:
    if requested_id is not None:
        record = db.get(InterpolationCalculation, requested_id)
        if record is None or record.dataset_id != dataset_id:
            raise NotFoundError(f"Calculation {requested_id} was not found for this dataset.")
        return record
    return db.query(InterpolationCalculation).filter(
        InterpolationCalculation.dataset_id == dataset_id
    ).order_by(InterpolationCalculation.created_at.desc(), InterpolationCalculation.id.desc()).first()


def _latest_comparison(db, dataset_id: int, requested_id: int | None) -> ComparisonResult | None:
    if requested_id is not None:
        record = db.get(ComparisonResult, requested_id)
        if record is None or record.dataset_id != dataset_id:
            raise NotFoundError(f"Comparison {requested_id} was not found for this dataset.")
        return record
    return db.query(ComparisonResult).filter(
        ComparisonResult.dataset_id == dataset_id
    ).order_by(ComparisonResult.created_at.desc(), ComparisonResult.id.desc()).first()


def _figure_bytes(figure) -> io.BytesIO:
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    buffer.seek(0)
    return buffer


def _curve_figure(records: list[dict], estimate_x: float | None) -> io.BytesIO:
    xs, ys, _ = prepare_points(records, min_points=2)
    coefficients, _, _ = divided_difference_table(xs, ys)
    grid_min = float(xs[0])
    grid_max = float(xs[-1])
    if estimate_x is not None:
        grid_min = min(grid_min, float(estimate_x))
        grid_max = max(grid_max, float(estimate_x))
    grid = np.linspace(grid_min, grid_max, 240)
    newton_values = [evaluate_newton(coefficients, xs, float(value))[0] for value in grid]
    lagrange_values = np.zeros_like(grid)
    for i in range(len(xs)):
        denominator, _, numerator_poly = lagrange_basis(xs, i)
        lagrange_values += float(ys[i]) * numerator_poly(grid) / denominator

    figure, axis = plt.subplots(figsize=(9, 4.2))
    axis.plot(grid, newton_values, color=PRIMARY, linewidth=2, label="Newton interpolation")
    axis.plot(grid, lagrange_values, color=ORANGE, linewidth=1.8, linestyle="--", label="Lagrange interpolation")
    axis.scatter(xs, ys, color=CYAN, s=55, zorder=5, label="Actual measurements")
    if estimate_x is not None:
        estimate = evaluate_newton(coefficients, xs, float(estimate_x))[0]
        axis.scatter([estimate_x], [estimate], color=ORANGE, s=110, marker="*", zorder=6, label="Estimated point")
    axis.set_xlabel("Time position (days)")
    axis.set_ylabel("Groundwater level")
    axis.set_title("Groundwater level and interpolating polynomials")
    axis.grid(alpha=0.25)
    axis.legend(loc="best", fontsize=8)
    figure.tight_layout()
    return _figure_bytes(figure)


def _error_figure(comparison: ComparisonResult | None) -> io.BytesIO | None:
    if comparison is None:
        return None
    chart = load_json(comparison.chart_data_json, {}).get("errors", [])
    if not chart:
        return None
    labels = [row["metric"] for row in chart]
    newton_values = [row["newton"] for row in chart]
    lagrange_values = [row["lagrange"] for row in chart]
    positions = np.arange(len(labels))
    width = 0.36
    figure, axis = plt.subplots(figsize=(9, 3.6))
    axis.bar(positions - width / 2, newton_values, width, label="Newton", color=PRIMARY)
    axis.bar(positions + width / 2, lagrange_values, width, label="Lagrange", color=ORANGE)
    axis.set_xticks(positions)
    axis.set_xticklabels(labels)
    axis.set_ylabel("Error")
    axis.set_title("Holdout validation error metrics")
    axis.grid(axis="y", alpha=0.25)
    axis.legend(fontsize=8)
    figure.tight_layout()
    return _figure_bytes(figure)


def _prediction_figure(comparison: ComparisonResult | None) -> io.BytesIO | None:
    if comparison is None:
        return None
    predictions = load_json(comparison.predictions_json, [])
    if not predictions:
        return None
    xs = [row["x"] for row in predictions]
    figure, axis = plt.subplots(figsize=(9, 3.6))
    axis.plot(xs, [row["actual"] for row in predictions], marker="o", color=CYAN, label="Actual")
    axis.plot(xs, [row["newton_predicted"] for row in predictions], marker="s", color=PRIMARY, label="Newton predicted")
    axis.plot(xs, [row["lagrange_predicted"] for row in predictions], marker="^", color=ORANGE, label="Lagrange predicted")
    axis.set_xlabel("Time position (days)")
    axis.set_ylabel("Groundwater level")
    axis.set_title("Holdout: actual versus predicted")
    axis.grid(alpha=0.25)
    axis.legend(fontsize=8)
    figure.tight_layout()
    return _figure_bytes(figure)


def _styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("TitleCustom", parent=styles["Title"], fontSize=22, textColor=colors.HexColor(PRIMARY), spaceAfter=6),
        "subtitle": ParagraphStyle("SubtitleCustom", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#475569"), spaceAfter=14),
        "heading": ParagraphStyle("HeadingCustom", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor(DARK), spaceBefore=12, spaceAfter=6),
        "body": ParagraphStyle("BodyCustom", parent=styles["BodyText"], fontSize=9, leading=13, alignment=TA_LEFT),
        "math": ParagraphStyle("MathCustom", parent=styles["BodyText"], fontName="Courier", fontSize=8, leading=11, backColor=colors.HexColor("#f1f5f9"), borderPadding=5, spaceAfter=6),
        "small": ParagraphStyle("SmallCustom", parent=styles["BodyText"], fontSize=8, leading=10, textColor=colors.HexColor("#475569")),
    }


def _table(data: list[list[str]], widths: list[float] | None = None, font_size: float = 8) -> Table:
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(DARK)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def generate_pdf_report(db, dataset_id: int, estimation_id: int | None, comparison_id: int | None) -> bytes:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise NotFoundError(f"Dataset {dataset_id} was not found.")
    records = [
        {
            "time_position": float(item.time_position),
            "level": float(item.level),
            "date_time": item.date_time,
            "unit": item.unit,
            "location": item.location,
        }
        for item in sorted(dataset.measurements, key=lambda item: item.time_position)
    ]
    if len(records) < 2:
        raise NotFoundError("At least two measurements are required to generate a report.")

    estimation = _latest_estimation(db, dataset_id, estimation_id)
    comparison = _latest_comparison(db, dataset_id, comparison_id)

    from app.services.lagrange import lagrange_interpolate
    from app.services.newton import newton_interpolate

    snapshot = load_json(estimation.input_snapshot_json, {}) if estimation else {}
    estimate_x = float(snapshot.get("x", np.median([record["time_position"] for record in records])))
    newton_result = newton_interpolate(records, estimate_x, allow_extrapolation=True)
    lagrange_result = lagrange_interpolate(records, estimate_x, allow_extrapolation=True)

    styles = _styles()
    story: list = []
    story.append(Paragraph("Numerical Estimation of Groundwater Levels", styles["title"]))
    story.append(
        Paragraph(
            "Polynomial Interpolation Report &bull; Newton divided differences and Lagrange basis polynomials",
            styles["subtitle"],
        )
    )
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(
        _table(
            [
                ["Field", "Value"],
                ["Dataset", dataset.name],
                ["Location", dataset.location or "Not specified"],
                ["Unit", dataset.unit],
                ["Measurements", str(len(records))],
                ["Generated", generated],
                ["Data provenance", "Illustrative sample data" if dataset.is_sample else "User-supplied measurements"],
            ],
            [45 * mm, 120 * mm],
        )
    )

    story.append(Paragraph("1. Groundwater measurements", styles["heading"]))
    measurement_rows = [["Time position (days)", "Date / label", "Level", "Unit", "Location"]]
    measurement_rows.extend(
        [
            [
                format_number(record["time_position"]),
                record["date_time"] or "-",
                format_number(record["level"]),
                record["unit"] or dataset.unit,
                record["location"] or "-",
            ]
            for record in records
        ]
    )
    story.append(_table(measurement_rows, [32 * mm, 35 * mm, 25 * mm, 22 * mm, 51 * mm]))

    story.append(Paragraph("2. Mathematical methods", styles["heading"]))
    story.append(
        Paragraph(
            "<b>Newton divided differences:</b> P(x) = f[x0] + sum_{k=1}^{n-1} f[x0,...,xk] * product_{j=0}^{k-1}(x - xj). "
            "Coefficients are computed recursively from the divided difference table.",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            "<b>Lagrange interpolation:</b> P(x) = sum_{i=0}^{n-1} yi * Li(x), "
            "Li(x) = product_{j != i} (x - xj) / (xi - xj).",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            "<b>Validation metrics:</b> MAE = sum|actual - predicted| / n; "
            "MSE = sum(actual - predicted)^2 / n; RMSE = sqrt(MSE).",
            styles["body"],
        )
    )

    story.append(Paragraph("3. Newton divided difference calculation", styles["heading"]))
    story.append(Paragraph(escape(newton_result["equation"]), styles["math"]))
    story.append(Paragraph(escape(newton_result["expanded_equation"]), styles["math"]))
    story.append(
        Paragraph(
            "Coefficients: " + ", ".join(format_number(value) for value in newton_result["coefficients"]),
            styles["body"],
        )
    )
    table_rows = [[header.replace(" divided diff", "") for header in newton_result["table_headers"]]]
    table_rows.extend(
        [
            [format_number(value) if value is not None else "-" for value in row]
            for row in newton_result["divided_difference_table"]
        ]
    )
    story.append(_table(table_rows, font_size=6.5))

    story.append(Paragraph("4. Lagrange calculation", styles["heading"]))
    story.append(Paragraph(escape(lagrange_result["equation"]), styles["math"]))
    story.append(Paragraph(escape(lagrange_result["expanded_equation"]), styles["math"]))
    basis_rows = [["i", "xi", "yi", "Li(x) at estimate", "yi * Li(x)"]]
    basis_rows.extend(
        [
            [
                str(term["index"]),
                format_number(term["xi"]),
                format_number(term["yi"]),
                format_number(term["basis_value"]),
                format_number(term["contribution"]),
            ]
            for term in lagrange_result["terms"]
        ]
    )
    story.append(_table(basis_rows, [15 * mm, 30 * mm, 30 * mm, 42 * mm, 42 * mm]))

    story.append(Paragraph("5. Estimated groundwater levels", styles["heading"]))
    estimate_rows = [
        ["Method", "Estimation point (days)", "Estimated level", "Type"],
        ["Newton", format_number(estimate_x), format_number(newton_result["estimate"]), newton_result["classification"]],
        ["Lagrange", format_number(estimate_x), format_number(lagrange_result["estimate"]), lagrange_result["classification"]],
    ]
    if estimation:
        estimate_rows.append(
            [
                "Saved calculation",
                format_number(estimation.estimation_point),
                format_number(estimation.estimated_level),
                estimation.calculation_type,
            ]
        )
    story.append(_table(estimate_rows, [45 * mm, 45 * mm, 40 * mm, 35 * mm]))
    comparison_data = load_json(comparison.chart_data_json, {}) if comparison else {}
    equivalence_text = comparison_data.get("equivalence_note") or (
        "Both methods implement the same interpolating polynomial; the difference at this point is "
        f"{format_number(abs(newton_result['estimate'] - lagrange_result['estimate']))}."
    )
    story.append(Paragraph(escape(str(equivalence_text)), styles["small"]))

    story.append(PageBreak())
    story.append(Paragraph("6. Method comparison and validation", styles["heading"]))
    if comparison:
        metrics_rows = [
            ["Metric", "Newton", "Lagrange"],
            ["MAE", format_number(comparison.newton_mae), format_number(comparison.lagrange_mae)],
            ["MSE", format_number(comparison.newton_mse), format_number(comparison.lagrange_mse)],
            ["RMSE", format_number(comparison.newton_rmse), format_number(comparison.lagrange_rmse)],
            [
                "Mean execution time (ms)",
                format_number(comparison.newton_time_ms),
                format_number(comparison.lagrange_time_ms),
            ],
        ]
        story.append(_table(metrics_rows, [60 * mm, 45 * mm, 45 * mm]))
        accuracy_statement = comparison_data.get("accuracy_statement") or (
            "Both methods provide equivalent interpolation accuracy."
            if comparison.winner == "tie"
            else f"{comparison.winner} achieved the lowest validation MAE."
        )
        story.append(Paragraph("<b>Accuracy verdict:</b> " + escape(str(accuracy_statement)), styles["body"]))
        story.append(Paragraph(escape(str(comparison_data.get("explanation", ""))), styles["small"]))
        efficiency = comparison_data.get("efficiency") or {}
        if efficiency.get("available"):
            newton_timing = efficiency["methods"]["newton"]["timings"]
            lagrange_timing = efficiency["methods"]["lagrange"]["timings"]
            efficiency_rows = [
                ["Operation (median ms)", "Newton", "Lagrange"],
                ["Initial construction", format_number(newton_timing["initial_construction_ms"]), format_number(lagrange_timing["initial_construction_ms"])],
                ["Add sixth measurement", format_number(newton_timing["add_measurement_ms"]), format_number(lagrange_timing["add_measurement_ms"])],
                ["Update polynomial", format_number(newton_timing["update_polynomial_ms"]), format_number(lagrange_timing["update_polynomial_ms"])],
            ]
            story.append(Spacer(1, 6))
            story.append(_table(efficiency_rows, [70 * mm, 40 * mm, 40 * mm]))
            story.append(
                Paragraph(
                    "<b>Computational verdict:</b> "
                    + escape(str(efficiency.get("computational_statement", ""))),
                    styles["body"],
                )
            )
            story.append(Paragraph(escape(str(efficiency.get("computational_explanation", ""))), styles["small"]))
            story.append(Paragraph(escape(str(comparison_data.get("math_explanation", ""))), styles["small"]))
        prediction_rows = [["x", "Actual", "Newton predicted", "Lagrange predicted"]]
        for row in load_json(comparison.predictions_json, []):
            prediction_rows.append(
                [
                    format_number(row["x"]),
                    format_number(row["actual"]),
                    format_number(row["newton_predicted"]),
                    format_number(row["lagrange_predicted"]),
                ]
            )
        story.append(_table(prediction_rows, [35 * mm, 40 * mm, 45 * mm, 45 * mm]))
    else:
        story.append(Paragraph("No comparison has been saved for this dataset yet.", styles["body"]))

    story.append(Paragraph("7. Graphs", styles["heading"]))
    curve = _curve_figure(records, estimate_x)
    story.append(Image(curve, width=170 * mm, height=79 * mm))
    error_figure = _error_figure(comparison)
    if error_figure:
        story.append(Spacer(1, 6))
        story.append(Image(error_figure, width=170 * mm, height=68 * mm))
    prediction_figure = _prediction_figure(comparison)
    if prediction_figure:
        story.append(Spacer(1, 6))
        story.append(Image(prediction_figure, width=170 * mm, height=68 * mm))

    story.append(Paragraph("8. Conclusion", styles["heading"]))
    if comparison is None:
        accuracy_sentence = (
            "A holdout comparison has not been saved for this dataset; run method comparison to determine "
            "which method has the lower validation MAE."
        )
    elif comparison.winner == "tie":
        accuracy_sentence = (
            "Holdout validation found the two methods effectively equal within the configured numerical "
            "tolerance, so neither is universally more accurate."
        )
    else:
        accuracy_sentence = (
            f"Holdout validation on known measurements selected {comparison.winner} by lowest MAE for this "
            "dataset and validation split only; this is not a universal ranking."
        )
    efficiency = comparison_data.get("efficiency") or {}
    computational_sentence = ""
    if efficiency.get("available"):
        computational_sentence = (
            f" The incremental experiment measured a median update of "
            f"{format_number(efficiency['median_total_update_ms']['newton'])} ms for Newton and "
            f"{format_number(efficiency['median_total_update_ms']['lagrange'])} ms for Lagrange; "
            f"the computational preference was {efficiency['computationally_preferred_method']} for this dataset, "
            "implementation, and hardware."
        )
    conclusion = (
        "Newton's divided difference form and the Lagrange basis form are two representations of the same "
        f"interpolating polynomial for the supplied measurements. {accuracy_sentence} "
        "Newton form is advantageous when measurements are added incrementally because existing coefficients can be "
        f"extended, while Lagrange form provides a direct construction of the polynomial.{computational_sentence} "
        "Extrapolation beyond the measured range should be treated with caution."
    )
    story.append(Paragraph(conclusion, styles["body"]))
    if dataset.is_sample:
        story.append(
            Paragraph(
                "Note: this dataset is labelled illustrative sample data and must not be interpreted as field measurements.",
                styles["small"],
            )
        )

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="Groundwater Estimation Report",
    )
    document.build(story)
    return buffer.getvalue()


def generate_csv_report(db, dataset_id: int, estimation_id: int | None, comparison_id: int | None) -> str:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise NotFoundError(f"Dataset {dataset_id} was not found.")
    estimation = _latest_estimation(db, dataset_id, estimation_id)
    comparison = _latest_comparison(db, dataset_id, comparison_id)

    rows: list[dict] = []
    for item in sorted(dataset.measurements, key=lambda item: item.time_position):
        rows.append(
            {
                "section": "measurement",
                "field": item.date_time or "",
                "value": float(item.level),
                "unit": item.unit,
                "details": f"time_position={item.time_position:g}; location={item.location or ''}",
            }
        )
    if estimation:
        rows.append(
            {
                "section": "estimation",
                "field": estimation.method,
                "value": estimation.estimated_level,
                "unit": dataset.unit,
                "details": (
                    f"x={estimation.estimation_point:g}; type={estimation.calculation_type}; "
                    f"equation={estimation.equation or ''}"
                ),
            }
        )
    if comparison:
        report_chart_data = load_json(comparison.chart_data_json, {})
        for method in ("newton", "lagrange"):
            for metric in ("mae", "mse", "rmse"):
                rows.append(
                    {
                        "section": "comparison_metric",
                        "field": f"{method}_{metric}",
                        "value": getattr(comparison, f"{method}_{metric}"),
                        "unit": "",
                        "details": f"accuracy_winner={comparison.winner}",
                    }
                )
        rows.append(
            {
                "section": "comparison_verdict",
                "field": "accuracy_statement",
                "value": report_chart_data.get("accuracy_statement", ""),
                "unit": "",
                "details": f"accuracy_winner={comparison.winner}",
            }
        )
        efficiency = report_chart_data.get("efficiency") or {}
        if efficiency.get("available"):
            rows.append(
                {
                    "section": "comparison_verdict",
                    "field": "computational_statement",
                    "value": efficiency.get("computational_statement", ""),
                    "unit": "",
                    "details": f"preferred={efficiency['computationally_preferred_method']}",
                }
            )
            for method in ("newton", "lagrange"):
                timings = efficiency["methods"][method]["timings"]
                for operation, value in timings.items():
                    rows.append(
                        {
                            "section": "efficiency_metric",
                            "field": f"{method}_{operation}",
                            "value": value,
                            "unit": "ms",
                            "details": f"repetitions={efficiency['repetitions']}",
                        }
                    )
        for row in load_json(comparison.predictions_json, []):
            rows.append(
                {
                    "section": "validation_prediction",
                    "field": f"x={row['x']:g}",
                    "value": row["actual"],
                    "unit": dataset.unit,
                    "details": f"newton={row['newton_predicted']}; lagrange={row['lagrange_predicted']}",
                }
            )
    frame = pd.DataFrame(rows, columns=["section", "field", "value", "unit", "details"])
    return frame.to_csv(index=False)
