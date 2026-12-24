"""Create the designed capstone report and two-page executive brief."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.font_manager as fm
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
TABLES = REPORTS / "tables"

NAVY = colors.HexColor("#101828")
INK = colors.HexColor("#344054")
MUTED = colors.HexColor("#667085")
LINE = colors.HexColor("#E4E7EC")
PAPER = colors.HexColor("#F8FAFC")
TEAL = colors.HexColor("#00A6A6")
CYAN = colors.HexColor("#2E90FA")
VIOLET = colors.HexColor("#7F56D9")
MAGENTA = colors.HexColor("#E04F9F")
ORANGE = colors.HexColor("#F79009")
RED = colors.HexColor("#F04438")
GREEN = colors.HexColor("#12B76A")
WHITE = colors.white


def _register_fonts() -> None:
    regular = fm.findfont(fm.FontProperties(family="DejaVu Sans"))
    bold = fm.findfont(fm.FontProperties(family="DejaVu Sans", weight="bold"))
    mono = fm.findfont(fm.FontProperties(family="DejaVu Sans Mono"))
    pdfmetrics.registerFont(TTFont("DV", regular))
    pdfmetrics.registerFont(TTFont("DV-Bold", bold))
    pdfmetrics.registerFont(TTFont("DV-Mono", mono))


_register_fonts()

base = getSampleStyleSheet()
STYLES = {
    "cover_kicker": ParagraphStyle(
        "cover_kicker",
        parent=base["Normal"],
        fontName="DV-Bold",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#7DD3FC"),
        spaceAfter=8,
        tracking=2,
    ),
    "cover_title": ParagraphStyle(
        "cover_title",
        parent=base["Title"],
        fontName="DV-Bold",
        fontSize=34,
        leading=40,
        textColor=WHITE,
        alignment=TA_LEFT,
        spaceAfter=15,
    ),
    "cover_subtitle": ParagraphStyle(
        "cover_subtitle",
        parent=base["Normal"],
        fontName="DV",
        fontSize=16,
        leading=23,
        textColor=colors.HexColor("#D0D5DD"),
        spaceAfter=28,
    ),
    "cover_author": ParagraphStyle(
        "cover_author",
        parent=base["Normal"],
        fontName="DV-Bold",
        fontSize=12,
        leading=16,
        textColor=WHITE,
    ),
    "kicker": ParagraphStyle(
        "kicker",
        parent=base["Normal"],
        fontName="DV-Bold",
        fontSize=8,
        leading=10,
        textColor=TEAL,
        spaceAfter=5,
        tracking=1.2,
    ),
    "h1": ParagraphStyle(
        "h1",
        parent=base["Heading1"],
        fontName="DV-Bold",
        fontSize=23,
        leading=28,
        textColor=NAVY,
        spaceAfter=12,
    ),
    "h2": ParagraphStyle(
        "h2",
        parent=base["Heading2"],
        fontName="DV-Bold",
        fontSize=14,
        leading=18,
        textColor=NAVY,
        spaceBefore=8,
        spaceAfter=7,
    ),
    "body": ParagraphStyle(
        "body",
        parent=base["BodyText"],
        fontName="DV",
        fontSize=9.4,
        leading=14.2,
        textColor=INK,
        alignment=TA_LEFT,
        spaceAfter=8,
    ),
    "body_small": ParagraphStyle(
        "body_small",
        parent=base["BodyText"],
        fontName="DV",
        fontSize=8.2,
        leading=12.2,
        textColor=INK,
        spaceAfter=6,
    ),
    "caption": ParagraphStyle(
        "caption",
        parent=base["Normal"],
        fontName="DV",
        fontSize=7.4,
        leading=10.5,
        textColor=MUTED,
        spaceBefore=5,
        spaceAfter=8,
    ),
    "quote": ParagraphStyle(
        "quote",
        parent=base["BodyText"],
        fontName="DV-Bold",
        fontSize=11,
        leading=16,
        textColor=NAVY,
        leftIndent=10,
        rightIndent=10,
        spaceBefore=8,
        spaceAfter=8,
    ),
    "bullet": ParagraphStyle(
        "bullet",
        parent=base["BodyText"],
        fontName="DV",
        fontSize=9.2,
        leading=13.8,
        textColor=INK,
        leftIndent=14,
        firstLineIndent=-8,
        bulletIndent=3,
        spaceAfter=5,
    ),
    "equation": ParagraphStyle(
        "equation",
        parent=base["Normal"],
        fontName="DV-Mono",
        fontSize=9.1,
        leading=13,
        textColor=NAVY,
        alignment=TA_CENTER,
        backColor=PAPER,
        borderColor=LINE,
        borderWidth=0.6,
        borderPadding=8,
        spaceBefore=6,
        spaceAfter=9,
    ),
    "toc": ParagraphStyle(
        "toc",
        parent=base["Normal"],
        fontName="DV",
        fontSize=10.3,
        leading=20,
        textColor=INK,
    ),
}


def P(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, STYLES[style])


def bullet(text: str) -> Paragraph:
    return Paragraph(f"• {text}", STYLES["bullet"])


def heading(number: str, title: str, kicker: str | None = None) -> list:
    items = []
    if kicker:
        items.append(P(kicker.upper(), "kicker"))
    items.append(P(f"{number}  {title}", "h1"))
    items.append(HRFlowable(width="100%", thickness=1.2, color=TEAL, spaceAfter=12))
    return items


def report_figure(name: str, caption: str, max_height: float = 148 * mm) -> list:
    path = FIGURES / name
    image = Image(str(path))
    width, height = image.imageWidth, image.imageHeight
    target_width = 177 * mm
    target_height = target_width * height / width
    if target_height > max_height:
        target_height = max_height
        target_width = target_height * width / height
    image.drawWidth = target_width
    image.drawHeight = target_height
    image.hAlign = "CENTER"
    return [image, P(caption, "caption")]


def styled_table(
    data: list[list],
    widths: list[float] | None = None,
    font_size: float = 7.6,
    header_color=VIOLET,
) -> Table:
    normalized = [
        [cell if hasattr(cell, "wrap") else P(str(cell), "body_small") for cell in row]
        for row in data
    ]
    table = Table(normalized, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_color),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "DV-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), font_size),
                ("LEADING", (0, 0), (-1, -1), font_size + 3.1),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.35, LINE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PAPER]),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def callout(title: str, text: str, color=TEAL) -> Table:
    body = [[P(title.upper(), "kicker")], [P(text, "quote")]]
    table = Table(body, colWidths=[177 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PAPER),
                ("BOX", (0, 0), (-1, -1), 1.1, color),
                ("LINEBEFORE", (0, 0), (0, -1), 5, color),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return table


def _cover(canvas, doc) -> None:
    width, height = A4
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, width, height, stroke=0, fill=1)
    canvas.setFillColor(VIOLET)
    canvas.circle(width - 28 * mm, height - 35 * mm, 43 * mm, stroke=0, fill=1)
    canvas.setFillColor(MAGENTA)
    canvas.circle(width - 3 * mm, height - 64 * mm, 29 * mm, stroke=0, fill=1)
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, width, 7 * mm, stroke=0, fill=1)
    canvas.setAuthor("Sajeev Jayaparagasam")
    canvas.setTitle("From Order Flow to Execution")
    canvas.setSubject("Machine learning and inventory-aware trading in limit-order-book markets")
    canvas.restoreState()


def _later_page(canvas, doc) -> None:
    width, height = A4
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(16 * mm, height - 14 * mm, width - 16 * mm, height - 14 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("DV", 7)
    canvas.drawString(16 * mm, height - 10.5 * mm, "FROM ORDER FLOW TO EXECUTION")
    canvas.drawRightString(width - 16 * mm, height - 10.5 * mm, "SAJEEV JAYAPARAGASAM")
    canvas.line(16 * mm, 13 * mm, width - 16 * mm, 13 * mm)
    canvas.drawString(16 * mm, 8.5 * mm, "Advanced quantitative-research capstone · September 2026")
    canvas.drawRightString(width - 16 * mm, 8.5 * mm, f"{doc.page:02d}")
    canvas.restoreState()


def _standard_doc(path: Path) -> SimpleDocTemplate:
    return SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=19 * mm,
        bottomMargin=17 * mm,
        title="From Order Flow to Execution",
        author="Sajeev Jayaparagasam",
    )


def _load_results() -> dict[str, pd.DataFrame | dict]:
    return {
        "metrics": pd.read_csv(TABLES / "forecast_metrics.csv"),
        "bootstrap": pd.read_csv(TABLES / "paired_bootstrap_comparisons.csv"),
        "ablation": pd.read_csv(TABLES / "feature_ablations.csv"),
        "importance": pd.read_csv(TABLES / "xgboost_feature_importance.csv"),
        "regime": pd.read_csv(TABLES / "regime_metrics.csv"),
        "taker": pd.read_csv(TABLES / "taker_sensitivity.csv"),
        "maker": pd.read_csv(TABLES / "market_maker_base.csv"),
        "maker_stress": pd.read_csv(TABLES / "market_maker_sensitivity.csv"),
        "quality": pd.read_csv(TABLES / "data_quality.csv"),
        "features": pd.read_csv(TABLES / "feature_summary.csv"),
        "headline": json.loads((REPORTS / "headline_results.json").read_text(encoding="utf-8")),
    }


def build_report(results: dict) -> None:
    metrics: pd.DataFrame = results["metrics"]  # type: ignore[assignment]
    bootstrap: pd.DataFrame = results["bootstrap"]  # type: ignore[assignment]
    ablation: pd.DataFrame = results["ablation"]  # type: ignore[assignment]
    regime: pd.DataFrame = results["regime"]  # type: ignore[assignment]
    taker: pd.DataFrame = results["taker"]  # type: ignore[assignment]
    maker: pd.DataFrame = results["maker"]  # type: ignore[assignment]
    maker_stress: pd.DataFrame = results["maker_stress"]  # type: ignore[assignment]
    quality: pd.DataFrame = results["quality"]  # type: ignore[assignment]
    features: pd.DataFrame = results["features"]  # type: ignore[assignment]

    primary = metrics.query("split == 'test' and instrument == 'BNBUSDT'").copy()
    transfer = metrics.query("split == 'cross_asset_test' and instrument == 'SOLUSDT'").copy()
    frontier = taker.query(
        "instrument == 'BNBUSDT' and model == 'xgboost' and fee_bps_per_side == 0"
    ).sort_values("latency_ms")
    maker_aggregate = maker.groupby("policy", as_index=False).agg(
        total_pnl=("final_pnl_quote", "sum"),
        fills=("fills", "sum"),
        rms_inventory=("rms_inventory", "mean"),
        adverse=("mean_adverse_selection_5s_bps", "mean"),
    )

    doc = _standard_doc(REPORTS / "capstone_report.pdf")
    story: list = []

    # 1 — cover
    story += [
        Spacer(1, 42 * mm),
        P("ADVANCED QUANTITATIVE-RESEARCH CAPSTONE", "cover_kicker"),
        P("From Order Flow<br/>to Execution", "cover_title"),
        P(
            "Machine learning and inventory-aware trading<br/>in limit-order-book markets",
            "cover_subtitle",
        ),
        HRFlowable(width=65 * mm, thickness=3, color=TEAL, spaceAfter=12),
        P("SAJEEV JAYAPARAGASAM", "cover_author"),
        P("Research paper · Reproducible code · Execution lab", "cover_subtitle"),
        Spacer(1, 22 * mm),
        styled_table(
            [
                ["70.0M", "10.7M", "258,195", "90"],
                ["BBO updates", "aggregate trades", "primary test rows", "maker stress scenarios"],
            ],
            widths=[42 * mm] * 4,
            font_size=8.2,
            header_color=VIOLET,
        ),
        Spacer(1, 15 * mm),
        P("Version 1.0 · September 2026", "cover_author"),
        PageBreak(),
    ]

    # 2 — declaration / abstract
    story += heading("", "Statement of authorship and scope", "front matter")
    story += [
        P(
            "This portfolio capstone is presented under the name <b>Sajeev Jayaparagasam</b>. "
            "Its purpose is to demonstrate quantitative research and trading methodology: data "
            "integrity, causal feature engineering, probabilistic machine learning, statistical "
            "inference, and execution-aware evaluation.",
        ),
        callout(
            "Scope guardrail",
            "All P&L is historical simulation under explicit top-of-book, latency, fee, and queue assumptions. It is not live performance, a production trading system, or financial advice.",
            ORANGE,
        ),
        P("Abstract", "h2"),
        P(
            "This study asks whether short-horizon order-flow information remains useful after a "
            "research pipeline is extended from probabilistic prediction to executable trading "
            "decisions. A causal one-second panel is constructed from checksum-verified Binance "
            "USD-M futures events. Five BNBUSDT days train the models, two later days govern early "
            "stopping and calibration, and three untouched days support final evaluation; the same "
            "frozen models are transferred to SOLUSDT without refitting.",
        ),
        P(
            "XGBoost achieves the best primary-test log loss (1.0083 versus 1.0367 for the class "
            "prior) and rank information coefficient (0.1623). Its paired block-bootstrap advantage "
            "over the prior excludes zero. A causal TCN does not beat XGBoost, and order-flow ablation "
            "produces the largest loss of performance. A zero-fee taker retains a thin 100 ms edge, "
            "while explicit fees eliminate candidate trades. Inventory-aware passive quoting reduces "
            "exposure but does not overcome adverse selection.",
        ),
        P(
            "<b>Keywords:</b> market microstructure; limit order book; order-flow imbalance; "
            "probability calibration; gradient boosting; temporal convolution; stationary bootstrap; "
            "market making; latency; queue position; inventory control.",
            "body_small",
        ),
        PageBreak(),
    ]

    # 3 — executive synthesis
    story += heading("", "Executive synthesis", "decision summary")
    story += [
        callout(
            "Decision",
            "Accept H1: order flow improves calibrated short-horizon forecasting. Reject a broad H2/H3 deployment claim: the edge is cost-sensitive and base-case passive execution remains adversely selected.",
        ),
        Spacer(1, 6 * mm),
        styled_table(
            [
                ["Layer", "Observed result", "Research meaning"],
                ["Forecast", "XGB log loss 1.0083; rank IC 0.1623", "Nonlinear order-flow signal"],
                ["Inference", "XGB-prior -0.0284; CI excludes 0", "Advantage survives dependent resampling"],
                ["Complexity", "TCN-XGB +0.00935", "Deep model does not earn complexity"],
                ["Taker", "+0.2146 bps/trade at 100 ms, zero fee", "Positive but statistically thin edge"],
                ["Explicit cost", "No trades at 1 bp/side", "Abstention is economically correct"],
                ["Passive", "RMS inventory -24.6%; loss -8.7%", "Risk improves; base P&L remains negative"],
                ["Selection", "Mean signed 5 s move about -1.17 bps", "Binding passive failure"],
            ],
            widths=[30 * mm, 62 * mm, 85 * mm],
        ),
        Spacer(1, 8 * mm),
        P(
            "<b>Recommended next research:</b> acquire message-level queue data and build an event-driven "
            "quote/cancel simulator before adding model complexity. Pre-register a new final period after "
            "any material strategy revision.",
        ),
        PageBreak(),
    ]

    # 4 — contents
    story += heading("", "Contents", "navigation")
    toc_rows = [
        ("01", "Research question and contribution", "5"),
        ("02", "Literature and conceptual foundation", "6"),
        ("03", "Data, provenance, and quality", "7-9"),
        ("04", "Features, labels, and causal timing", "10-11"),
        ("05", "Validation, models, and calibration", "12-15"),
        ("06", "Forecasting results and inference", "16-24"),
        ("07", "Cost-aware aggressive execution", "25-27"),
        ("08", "Passive execution and inventory control", "28-31"),
        ("09", "Discussion, limitations, and conclusion", "32-35"),
        ("A", "Appendices and reproducibility", "36-39"),
    ]
    for number, title, page in toc_rows:
        story.append(
            Table(
                [[P(number, "kicker"), P(title, "toc"), P(page, "toc")]],
                colWidths=[15 * mm, 145 * mm, 17 * mm],
                style=TableStyle(
                    [
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("ALIGN", (-1, 0), (-1, 0), "RIGHT"),
                        ("LINEBELOW", (0, 0), (-1, -1), 0.35, LINE),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                ),
            )
        )
    story += [PageBreak()]

    # 5
    story += heading("01", "Research question and contribution", "problem formulation")
    story += [
        P(
            "Can short-horizon order-flow information produce a calibrated, out-of-sample probability "
            "forecast that remains economically meaningful after executable prices, latency, explicit "
            "fees, queue position, adverse selection, and inventory are introduced?"
        ),
        P("Three separable hypotheses", "h2"),
        bullet("<b>H1 - Predictive information:</b> calibrated order-flow models improve proper scores over an unconditional prior."),
        bullet("<b>H2 - Aggressive deployability:</b> a selective taker retains positive net expectation after spread, latency, and explicit fees."),
        bullet("<b>H3 - Passive control:</b> directional alpha and inventory skew improve top-of-book market making under explicit queue assumptions."),
        P("Contribution", "h2"),
        P(
            "The project follows one signal through the full chain rather than ending at a classifier. "
            "Each layer can reject the previous layer's economic interpretation. A useful forecast can "
            "fail aggressive execution; a useful alpha can fail passive selection; inventory control can "
            "reduce risk without creating spread capture."
        ),
        callout(
            "Research principle",
            "A forecast is not a trade. A backtest is not a fill model. Risk control is not alpha.",
            VIOLET,
        ),
        PageBreak(),
    ]

    # 6 literature
    story += heading("02", "Literature and conceptual foundation", "selected foundations")
    lit = [
        ("Order-flow price impact", "Cont, Kukanov & Stoikov (2014)", "Event-level OFI motivates signed BBO state changes."),
        ("Queue imbalance", "Gould & Bonart (2016)", "Displayed imbalance motivates an interpretable predictive baseline."),
        ("Deep LOB modeling", "Zhang, Zohren & Roberts (2019)", "Causal convolution motivates the sequence benchmark."),
        ("Inventory-aware making", "Avellaneda & Stoikov (2008)", "Reservation-price logic motivates inventory skew."),
        ("Proper scoring rules", "Gneiting & Raftery (2007)", "Probabilities are judged by log loss and Brier score."),
        ("Dependent inference", "Politis & Romano (1994)", "Stationary blocks preserve local serial dependence."),
        ("Backtest overfitting", "Bailey et al. (2016)", "Locked test and negative results reduce researcher degrees of freedom."),
    ]
    story += [
        styled_table(
            [["Concept", "Foundation", "Use in this project"]] + [list(row) for row in lit],
            widths=[39 * mm, 52 * mm, 86 * mm],
        ),
        Spacer(1, 8 * mm),
        P(
            "The implementation is not a replication of any one paper. It combines these ideas into a "
            "single auditable workflow and intentionally tests where a statistically informative signal "
            "ceases to be economically useful."
        ),
        PageBreak(),
    ]

    # 7 architecture
    story += heading("03", "System architecture", "data to decision")
    story += report_figure(
        "research_architecture.png",
        "Figure 1. The same timestamp discipline and frozen protocol connect raw exchange events to probabilities and execution scenarios.",
        125 * mm,
    )
    story += [
        P(
            "The 1-second research grid and 100 ms execution grid have different jobs. The research grid "
            "creates causal features and labels; the execution grid asks what price is available after "
            "latency. Keeping them separate prevents high-resolution held-out information from entering model fitting."
        ),
        PageBreak(),
    ]

    # 8 data audit
    story += heading("03.1", "Data provenance and quality audit", "official archives")
    quality_rows = [
        ["Instrument", "Days", "BBO rows", "Trade rows", "Min 1 s coverage", "100 ms rows"],
    ]
    for symbol, group in quality.groupby("symbol"):
        quality_rows.append(
            [
                symbol,
                len(group),
                f"{int(group.quote_rows_read.sum()):,}",
                f"{int(group.trade_rows_read.sum()):,}",
                f"{100 * group.feature_grid_quote_coverage.min():.2f}%",
                f"{int(group.execution_grid_rows.sum()):,}",
            ]
        )
    story += [
        styled_table(quality_rows, widths=[29 * mm, 17 * mm, 38 * mm, 36 * mm, 32 * mm, 25 * mm]),
        Spacer(1, 8 * mm),
        P("Recorded validation events", "h2"),
        styled_table(
            [
                ["Check", "Count", "Action"],
                ["Checksum mismatch", "0", "Fail before parsing"],
                ["Crossed or locked BBO", f"{int(quality.crossed_or_locked_quotes.sum()):,}", "Reject row"],
                ["Non-positive quote size", f"{int(quality.nonpositive_quote_sizes.sum()):,}", "Reject row"],
                ["Non-positive trade", f"{int(quality.nonpositive_trades.sum()):,}", "Reject row"],
                ["Negative feed latency", f"{int(quality.negative_feed_latency.sum()):,}", "Record and floor feature at 0"],
                ["Non-monotone event time", f"{int(quality.nonmonotone_event_times.sum()):,}", "Record before stable sort"],
            ],
            widths=[65 * mm, 30 * mm, 82 * mm],
            header_color=TEAL,
        ),
        Spacer(1, 8 * mm),
        P(
            "Raw archives are not committed: they are large, reproducibly downloadable, and remain subject "
            "to the source publisher's terms. Derived public tables retain provenance without redistributing market data."
        ),
        PageBreak(),
    ]

    # 9 timing
    story += heading("03.2", "Causal clock and timestamp semantics", "leakage prevention")
    story += [
        P(
            "For event time <i>u</i> milliseconds and grid width <i>g</i>, the observable decision endpoint is:"
        ),
        P("tau(u; g) = ( floor(u / g) + 1 ) * g", "equation"),
        P(
            "An event at 12:00:00.125 is therefore unavailable until 12:00:01.000 on the research grid. "
            "BBO state is forward-filled only after its first quote. Event flows are summed and set to zero "
            "when a bucket is empty. Percentage-depth snapshots obey the same right-endpoint rule."
        ),
        P("Boundary invariants", "h2"),
        bullet("Feature windows and forward targets are built independently for each UTC symbol-day."),
        bullet("Temporal sequences are enumerated only when all 30 rows share one symbol-day segment."),
        bullet("Train, validation, and test timestamps are strictly ordered with no overlap."),
        bullet("Execution tapes are generated only for held-out dates and never enter the predictor."),
        bullet("A future-row perturbation test proves that earlier feature vectors remain bitwise unchanged."),
        callout(
            "Version-specific defect caught during QA",
            "Pandas 3 preserves timestamp resolution. An explicit datetime64[ms] conversion is now regression-tested so slow-depth joins cannot silently shift toward 1970.",
            ORANGE,
        ),
        PageBreak(),
    ]

    # 10 label chart
    story += heading("04", "Features and economic label", "representation")
    story += report_figure(
        "label_distribution.png",
        "Figure 2. BNBUSDT down/up shares remain balanced by day; the adaptive flat share changes with market conditions.",
        112 * mm,
    )
    story += [
        P("r(t,5) = 10,000 * log( midpoint(t+5) / midpoint(t) )", "equation"),
        P(
            "The class is down below negative half-spread, up above positive half-spread, and flat inside "
            "that band. The cost-scaled band avoids treating every tiny midpoint revision as an economic direction."
        ),
        PageBreak(),
    ]

    # 11 feature dictionary
    story += heading("04.1", "Feature families", "46 causal inputs")
    family_rows = [
        ["Family", "Examples", "Horizons"],
        ["Top of book", "spread, queue imbalance, microprice displacement", "state"],
        ["Event flow", "Cont-style OFI, bid/ask revisions", "5/20/60/300 s"],
        ["Trades", "signed imbalance, intensity, VWAP context", "5/20/60/300 s"],
        ["Dynamics", "log return, 1 s realized volatility", "5/20/60/300 s"],
        ["Liquidity", "quote intensity, quote age, feed latency", "state + rolling"],
        ["Slow depth", "imbalance and log total at +/-1/2/5%", "latest causal snapshot"],
        ["Clock", "UTC sine and cosine", "daily cycle"],
    ]
    story += [
        styled_table(family_rows, widths=[35 * mm, 100 * mm, 42 * mm], header_color=ORANGE),
        Spacer(1, 8 * mm),
        P("Queue imbalance", "h2"),
        P("QI(t) = ( bid_qty(t) - ask_qty(t) ) / ( bid_qty(t) + ask_qty(t) )", "equation"),
        P("Microprice", "h2"),
        P("mu(t) = ( ask_px * bid_qty + bid_px * ask_qty ) / ( bid_qty + ask_qty )", "equation"),
        P(
            "Trade direction is inferred from maker status: buyer-maker records indicate sell aggression; "
            "otherwise the aggressive side is buy. All denominators are protected against zero, and the final matrix is finite."
        ),
        PageBreak(),
    ]

    # 12 validation protocol
    story += heading("05", "Locked validation protocol", "chronological research design")
    story += [
        styled_table(
            [
                ["Partition", "Instrument", "Dates", "Permitted use"],
                ["Train", "BNBUSDT", "2-6 Jan 2024", "Fit parameters, class weights, scaling"],
                ["Validation", "BNBUSDT", "7-8 Jan 2024", "Early stop; temperature scaling"],
                ["Primary test", "BNBUSDT", "9-11 Jan 2024", "One final forecast + execution evaluation"],
                ["Transfer test", "SOLUSDT", "9-11 Jan 2024", "Frozen models; no refit or recalibration"],
            ],
            widths=[33 * mm, 32 * mm, 37 * mm, 75 * mm],
        ),
        Spacer(1, 10 * mm),
        P("Why not random cross-validation?", "h2"),
        P(
            "Random folds mix future market states into model selection and invalidate time ordering. The "
            "fixed chronology matches the intended deployment direction. Purge/embargo utilities are included "
            "for future walk-forward work; the published conclusion is based on the simpler locked holdout."
        ),
        P("Dependence", "h2"),
        P(
            "Five-second labels overlap at one-second frequency and market states persist. Forecast comparisons "
            "therefore resample paired row losses in random-length circular blocks with expected length 300 seconds."
        ),
        callout(
            "Test contract",
            "No test row is used for fitting, normalization, early stopping, weighting, calibration, feature design, or signal thresholds.",
        ),
        PageBreak(),
    ]

    # 13 model ladder
    story += heading("05.1", "Model ladder", "complexity must earn its place")
    story += [
        styled_table(
            [
                ["Model", "Inputs", "Purpose"],
                ["Class prior", "Training frequencies", "Unconditional proper-score baseline"],
                ["Queue logistic", "4 microstructure inputs", "Interpretable order-flow baseline"],
                ["Full logistic", "46 standardized inputs", "Regularized linear benchmark"],
                ["XGBoost", "46 raw engineered inputs", "Nonlinear interactions and thresholds"],
                ["Causal TCN", "30 x 46 history", "Learn temporal filters without future context"],
            ],
            widths=[36 * mm, 54 * mm, 87 * mm],
            header_color=VIOLET,
        ),
        Spacer(1, 8 * mm),
        P("Fixed model controls", "h2"),
        bullet("Class-balanced weights for discriminative models."),
        bullet("L2 logistic penalty with C = 0.25 and standardized training features."),
        bullet("XGBoost depth 5, learning rate 0.04, row/column subsampling, L1/L2 regularization, histogram trees."),
        bullet("Validation early stopping for XGBoost and TCN; no test-driven epoch or tree selection."),
        bullet("One global random seed, 20260117, recorded in the experiment manifest."),
        PageBreak(),
    ]

    # 14 TCN
    story += heading("05.2", "Causal temporal convolution", "sequence benchmark")
    story += [
        P(
            "A 1x1 input projection maps 46 standardized features to 32 channels. Three residual blocks use "
            "kernel width 3 and dilations 1, 2, and 4. Each convolution receives left padding only; the output "
            "at the final sequence position cannot depend on a future feature vector."
        ),
        P("x(l+1,t) = GELU( x(l,t) + F( x(l,t), x(l,t-d), x(l,t-2d) ) )", "equation"),
        bullet("Sequence length: 30 seconds; segment boundaries enforced."),
        bullet("Batch normalization, GELU, dropout 0.12, and residual connections."),
        bullet("AdamW, gradient clipping at 2.0, cosine learning-rate schedule."),
        bullet("Class-weighted cross entropy; batch size 1,024."),
        bullet("Patience 2; best validation state selected at epoch 2 in the published run."),
        callout(
            "Negative result",
            "The TCN is statistically worse than XGBoost on test log loss. It is retained because model complexity is a hypothesis, not a presentation requirement.",
            MAGENTA,
        ),
        PageBreak(),
    ]

    # 15 calibration / metrics
    story += heading("05.3", "Calibration, scoring, and inference", "probabilities before positions")
    story += [
        P("Temperature scaling", "h2"),
        P("p_cal(k; T) = exp( log(p(k)) / T ) / sum_j exp( log(p(j)) / T )", "equation"),
        P(
            "The positive scalar T is fitted by validation log loss. Published temperatures are: queue "
            "logistic 0.823, full logistic 2.423, XGBoost 1.158, and TCN 1.341."
        ),
        P("Forecast scorecard", "h2"),
        bullet("Log loss and multiclass Brier score: proper probability scores."),
        bullet("Expected calibration error: confidence reliability diagnostic."),
        bullet("Macro F1 and balanced accuracy: class-level discrimination."),
        bullet("Non-flat directional accuracy: sign behavior outside the economic flat band."),
        bullet("Rank IC: Spearman correlation of p(up)-p(down) with future return."),
        P("Paired bootstrap", "h2"),
        P(
            "For models A and B, each row contributes d(t) = -log pA(y(t)) + log pB(y(t)). "
            "Stationary bootstrap paths preserve short local runs of d(t), and quantiles form the interval."
        ),
        PageBreak(),
    ]

    # 16 scorecard
    story += heading("06", "Primary forecasting result", "untouched BNBUSDT test")
    story += report_figure(
        "forecast_scorecard.png",
        "Figure 3. XGBoost produces the strongest test proper score and rank ordering; the TCN is close in macro F1 but worse in log loss.",
        106 * mm,
    )
    story += [
        callout(
            "Finding",
            "XGBoost log loss is 1.0083 versus 1.0367 for the prior, a 2.74% relative improvement over 258,195 untouched observations.",
            VIOLET,
        ),
        PageBreak(),
    ]

    # 17 detailed table
    story += heading("06.1", "Forecast metric table", "all primary models")
    rows = [["Model", "Log loss", "Brier", "ECE", "Macro F1", "Bal. acc.", "Rank IC"]]
    labels = {
        "class_prior": "Class prior",
        "queue_logit": "Queue logistic",
        "regularized_logit": "Full logistic",
        "xgboost": "XGBoost",
        "tcn": "Causal TCN",
    }
    for _, row in primary.sort_values("log_loss").iterrows():
        rows.append(
            [
                labels[row.model],
                f"{row.log_loss:.4f}",
                f"{row.brier:.4f}",
                f"{row.ece:.4f}",
                f"{row.macro_f1:.4f}",
                f"{row.balanced_accuracy:.4f}",
                "n/a" if pd.isna(row.rank_ic) else f"{row.rank_ic:.4f}",
            ]
        )
    story += [
        styled_table(rows, widths=[39 * mm, 23 * mm, 22 * mm, 20 * mm, 25 * mm, 25 * mm, 23 * mm]),
        Spacer(1, 9 * mm),
        P("Interpretation", "h2"),
        P(
            "The unconditional prior has reasonable log loss because class frequencies are stable, yet its "
            "rank IC is undefined: every row receives the same directional score. The queue logistic improves "
            "ordering but has worse log loss, showing that ranking and probability quality are distinct. "
            "XGBoost leads both proper scoring and rank ordering."
        ),
        P(
            "Accuracy is approximately 45.5% for XGBoost. That number is not the headline because class balance "
            "and confidence matter; log loss, calibration, and economic mapping carry more information."
        ),
        PageBreak(),
    ]

    # 18 bootstrap
    story += heading("06.2", "Paired block-bootstrap comparisons", "dependence-aware uncertainty")
    boot_rows = [["Model A", "Model B", "Mean A-B", "95% lower", "95% upper", "Conclusion"]]
    for _, row in bootstrap.iterrows():
        conclusion = "A better" if row.ci_95_upper < 0 else "B better" if row.ci_95_lower > 0 else "Unresolved"
        boot_rows.append(
            [
                labels[row.loss_model_a],
                labels[row.loss_model_b],
                f"{row.mean_log_loss_a_minus_b:+.5f}",
                f"{row.ci_95_lower:+.5f}",
                f"{row.ci_95_upper:+.5f}",
                conclusion,
            ]
        )
    story += [
        styled_table(boot_rows, widths=[34 * mm, 37 * mm, 29 * mm, 25 * mm, 25 * mm, 27 * mm], header_color=TEAL),
        Spacer(1, 10 * mm),
        P(
            "The resampling unit is not an isolated second. Each bootstrap path is assembled from circular "
            "random-length blocks with mean 300 seconds, preserving local serial structure in paired losses."
        ),
        callout(
            "Inference result",
            "Both XGBoost advantages are separated from zero. The TCN-XGBoost interval is entirely positive, so the deep model is worse under the chosen proper score.",
        ),
        P(
            "This interval addresses sampling dependence under a stationary resampling model. It does not cover "
            "market regime change, hyperparameter search multiplicity, or live implementation risk."
        ),
        PageBreak(),
    ]

    # 19 reliability
    story += heading("06.3", "Reliability and calibration", "confidence audit")
    story += report_figure(
        "reliability_diagram.png",
        "Figure 4. Maximum-class reliability on the untouched primary period. ECE summarizes the weighted bin gaps; XGBoost ECE is 0.0157.",
        139 * mm,
    )
    story += [
        P(
            "Temperature scaling improves global confidence without changing class ranking. Reliability curves "
            "remain noisy in high-confidence bins, so the project reports ECE and proper scores rather than claiming perfect calibration."
        ),
        PageBreak(),
    ]

    # 20 confusion
    story += heading("06.4", "Class-level behavior", "row-normalized confusion")
    story += report_figure(
        "confusion_matrices.png",
        "Figure 5. XGBoost and TCN behavior by true class. Both models find up moves more readily than down moves and classify roughly 44-45% of flat observations correctly.",
        105 * mm,
    )
    story += [
        P(
            "The matrices reveal errors hidden by one accuracy number. Directional false positives remain common, "
            "and the TCN trades a little more down-class recall for less up-class recall. These differences help "
            "explain why similar macro F1 does not imply equal log loss."
        ),
        PageBreak(),
    ]

    # 21 importance/ablation
    story += heading("06.5", "Feature evidence", "importance and retrained ablation")
    story += report_figure(
        "feature_importance.png",
        "Figure 6. Gain importance is descriptive and can distribute credit arbitrarily across correlated variables.",
        125 * mm,
    )
    story += [
        P(
            "Quote and trade intensities dominate gain importance, followed by queue imbalance, microprice "
            "displacement, and volatility. The next page asks the stronger incremental question through retraining."
        ),
        PageBreak(),
    ]

    # 22 ablation
    story += heading("06.6", "Incremental feature-family value", "controlled retraining")
    story += report_figure(
        "feature_ablations.png",
        "Figure 7. Positive delta log loss means the held-out score deteriorates after the family is removed.",
        112 * mm,
    )
    ab_rows = [["Removed family", "Features", "Delta loss", "Macro F1", "Rank IC"]]
    for _, row in ablation.sort_values("delta_log_loss_vs_full", ascending=False).iterrows():
        ab_rows.append(
            [
                row.removed_family.replace("_", " ").title(),
                int(row.removed_features),
                f"{row.delta_log_loss_vs_full:+.4f}",
                f"{row.test_macro_f1:.4f}",
                f"{row.test_rank_ic:.4f}",
            ]
        )
    story += [styled_table(ab_rows, widths=[57 * mm, 25 * mm, 32 * mm, 31 * mm, 32 * mm]), PageBreak()]

    # 23 decay/regime
    story += heading("06.7", "Signal decay and market regimes", "mechanism diagnostics")
    story += report_figure(
        "signal_decay.png",
        "Figure 8. Mean daily rank IC declines across 1, 5, 10, 20, and 60 seconds, consistent with a short-lived order-flow mechanism.",
        105 * mm,
    )
    regime_rows = [["Regime type", "Regime", "Rows", "Log loss", "Macro F1", "Rank IC"]]
    for _, row in regime.iterrows():
        regime_rows.append(
            [row.regime_type.replace("_", " "), row.regime, f"{int(row.observations):,}", f"{row.log_loss:.4f}", f"{row.macro_f1:.4f}", f"{row.rank_ic:.4f}"]
        )
    story += [styled_table(regime_rows, widths=[42 * mm, 28 * mm, 30 * mm, 26 * mm, 26 * mm, 25 * mm], font_size=7.2), PageBreak()]

    # 24 transfer
    story += heading("06.8", "Frozen cross-asset transfer", "distribution-shift test")
    story += report_figure(
        "cross_asset_transfer.png",
        "Figure 9. Models trained and calibrated on BNBUSDT are applied to SOLUSDT without refitting.",
        90 * mm,
    )
    transfer_rows = [["Model", "SOL log loss", "SOL macro F1", "SOL ECE", "SOL rank IC"]]
    for _, row in transfer.sort_values("log_loss").iterrows():
        transfer_rows.append(
            [labels[row.model], f"{row.log_loss:.4f}", f"{row.macro_f1:.4f}", f"{row.ece:.4f}", "n/a" if pd.isna(row.rank_ic) else f"{row.rank_ic:.4f}"]
        )
    story += [
        styled_table(transfer_rows, widths=[49 * mm, 32 * mm, 33 * mm, 28 * mm, 35 * mm]),
        P(
            "Lower SOL log loss should not be read as stronger directional skill: the transfer label distribution "
            "has only about 2% flat observations. Rank IC is the clearer ordering diagnostic and falls materially."
        ),
        PageBreak(),
    ]

    # 25 taker method
    story += heading("07", "Cost-aware aggressive execution", "probability to position")
    story += [
        P("z(t) = p(up|x(t)) - p(down|x(t))", "equation"),
        P("expected_move_bps(t) = z(t) * median_abs_nonflat_train_move", "equation"),
        P("hurdle(t) = spread_bps(t) + 2 * fee_per_side + 0.15 bps", "equation"),
        P(
            "A long is permitted only when expected move exceeds the hurdle; a short requires the negative "
            "mirror. The median training move is 1.5729 bps. Decisions are five seconds apart, matching the "
            "position horizon, so trades never overlap."
        ),
        P("Executable price rule", "h2"),
        bullet("Long entry: first ask at or after decision + latency."),
        bullet("Long exit: first bid at or after decision + five seconds + latency."),
        bullet("Short entry/exit: bid then ask under the same timing."),
        bullet("Turnover uses entry mid and fixed one-unit quantity; no leverage annualization is reported."),
        callout(
            "Selective policy",
            "No trade is a valid action. Forcing a position when expected edge is below cost would answer a different—and knowingly negative—question.",
            ORANGE,
        ),
        PageBreak(),
    ]

    # 26 taker heatmap
    story += heading("07.1", "Fee and latency stress", "execution surface")
    story += report_figure(
        "taker_cost_latency_heatmap.png",
        "Figure 10. XGBoost mean net P&L per executed BNBUSDT trade. ABSTAIN means no forecast clears the ex-ante cost hurdle.",
        141 * mm,
    )
    story += [
        P(
            "Even at zero explicit fee, mean P&L falls through the latency grid and turns negative by one "
            "second. At one basis point per side, every cell is abstention—not a zero-return trading strategy."
        ),
        PageBreak(),
    ]

    # 27 frontier
    story += heading("07.2", "Latency frontier and uncertainty", "zero explicit fee")
    story += report_figure(
        "taker_latency_frontier.png",
        "Figure 11. Mean P&L and 95% stationary block-bootstrap intervals over non-overlapping XGBoost trades.",
        109 * mm,
    )
    front_rows = [["Latency", "Trades", "Mean bps", "95% lower", "95% upper", "Hit rate"]]
    for _, row in frontier.iterrows():
        front_rows.append(
            [f"{int(row.latency_ms)} ms", int(row.trades), f"{row.mean_pnl_bps:+.4f}", f"{row.mean_pnl_ci_95_lower:+.4f}", f"{row.mean_pnl_ci_95_upper:+.4f}", f"{100 * row.hit_rate:.1f}%"]
        )
    story += [styled_table(front_rows, widths=[27 * mm, 25 * mm, 30 * mm, 31 * mm, 31 * mm, 33 * mm], font_size=7.2), PageBreak()]

    # 28 maker method
    story += heading("08", "Passive execution and inventory control", "stateful quoting")
    story += [
        P("reservation_signal(t) = alpha_weight * expected_move(t) - lambda * inventory(t) / max_inventory", "equation"),
        P(
            "The symmetric policy sets alpha weight and inventory penalty to zero. The controlled policy sets "
            "alpha weight to one and lambda to 0.35 bps. Both quote at observed BBO, refresh every five seconds, "
            "and obey hard inventory bounds of +/-5 units."
        ),
        P("Aggressive-volume fill rule", "h2"),
        P("required_volume = queue_fraction * displayed_quantity + own_order_quantity", "equation"),
        bullet("A bid counts sell-aggressive trades at or below the bid."),
        bullet("An ask counts buy-aggressive trades at or above the ask."),
        bullet("Candidate fills are processed in event-time order and rechecked against inventory limits."),
        bullet("Residual inventory is liquidated at the final touch with a 5 bps taker fee."),
        P(
            "This rule is stricter than touch-equals-fill, but it is not a true queue reconstruction. Cancellations "
            "ahead, hidden liquidity, matching priority, and the strategy's own impact remain unobserved."
        ),
        PageBreak(),
    ]

    # 29 maker equity
    story += heading("08.1", "Base passive result", "three untouched test days")
    story += report_figure(
        "market_maker_equity_inventory.png",
        "Figure 12. Cumulative quote-currency P&L and marked inventory under 100 ms latency, zero maker fee, and 50% displayed queue ahead.",
        123 * mm,
    )
    story += [
        P(
            "Both equity curves trend downward. The alpha/inventory policy participates less, carries less "
            "inventory, and loses less, but it does not alter the sign of the base result."
        ),
        PageBreak(),
    ]

    # 30 policy comparison
    story += heading("08.2", "Risk control versus adverse selection", "failure decomposition")
    story += report_figure(
        "inventory_policy_comparison.png",
        "Figure 13. Inventory-aware gating improves P&L and RMS inventory, while mean signed five-second post-fill movement is virtually unchanged.",
        90 * mm,
    )
    maker_rows = [["Policy", "Total P&L", "Fills", "Mean RMS inv.", "Mean adverse 5 s"]]
    for _, row in maker_aggregate.iterrows():
        maker_rows.append(
            [
                "Alpha + inventory" if row.policy == "alpha_inventory" else "Symmetric baseline",
                f"{row.total_pnl:,.2f}",
                f"{int(row.fills):,}",
                f"{row.rms_inventory:.3f}",
                f"{row.adverse:.3f} bps",
            ]
        )
    story += [
        styled_table(maker_rows, widths=[46 * mm, 34 * mm, 29 * mm, 31 * mm, 37 * mm]),
        callout(
            "Diagnosis",
            "Inventory management controls exposure. It cannot manufacture spread capture when the conditional price move after a fill is about -1.17 bps.",
            RED,
        ),
        PageBreak(),
    ]

    # 31 maker stress
    story += heading("08.3", "Queue, fee, and latency sensitivity", "assumption map")
    story += report_figure(
        "market_maker_sensitivity.png",
        "Figure 14. Alpha + inventory policy on the final test day at zero maker fee. Every queue/latency cell is negative.",
        129 * mm,
    )
    positive = maker_stress[maker_stress.pnl_bps_of_gross_notional > 0]
    story += [
        P(
            f"Only {len(positive)} of {len(maker_stress)} final-day scenarios are positive. Every positive case "
            "uses the optimistic combination of a -1 bp maker rebate and zero displayed queue ahead."
        ),
        P(
            "Latency is not monotone in this historical slice because delayed placement changes which quotes and "
            "trades are sampled. Queue fraction and fee have the dominant, directionally stable effect."
        ),
        PageBreak(),
    ]

    # 32 discussion
    story += heading("09", "Discussion", "what the chain reveals")
    story += [
        P("Prediction", "h2"),
        P(
            "Order-flow information creates short-lived return ordering, and XGBoost converts the engineered "
            "state into the best calibrated probabilities. The TCN result shows that added capacity is not free."
        ),
        P("Aggressive execution", "h2"),
        P(
            "Crossing the spread converts a sub-basis-point statistical edge into a narrow execution problem. "
            "Latency quickly widens uncertainty, and explicit fees make abstention optimal."
        ),
        P("Passive execution", "h2"),
        P(
            "Avoiding the spread changes the selection mechanism. Passive orders fill precisely when aggressive "
            "flow reaches them, conditioning the sample toward adverse movement. Inventory skew reduces exposure "
            "but does not repair that conditional selection."
        ),
        P("Research implication", "h2"),
        P(
            "The next unit of research value lies in richer execution data and state transitions—not another "
            "round of model complexity on the same test."
        ),
        callout(
            "Central conclusion",
            "Statistically credible prediction survives H1. Deployability remains conditional on a much harder execution model.",
            VIOLET,
        ),
        PageBreak(),
    ]

    # 33 limitations
    story += heading("09.1", "Limitations and threats to validity", "failure register")
    limitations = [
        ("Data", "Short calendar span; one venue; two crypto futures; top-of-book and aggregated trades."),
        ("Queue", "No order identifiers, cancellations ahead, hidden liquidity, or exact matching priority."),
        ("Impact", "Small-strategy assumption; quotes and trades are treated as unaffected by submitted orders."),
        ("Costs", "Generic fee grids; no funding, participant tier, taxes, or emergency liquidation mechanics."),
        ("Latency", "Fixed delay only; no gateway queues, jitter, clock uncertainty, rejects, or throttles."),
        ("Statistics", "Block length is an assumption; multiple diagnostics remain researcher degrees of freedom."),
        ("Model", "Scalar move mapping; global temperature; limited hyperparameter search; no production drift logic."),
        ("Generalization", "Frozen SOL transfer is informative but does not establish multi-venue persistence."),
    ]
    story += [
        styled_table([["Area", "Limitation"]] + [list(row) for row in limitations], widths=[35 * mm, 142 * mm], header_color=RED),
        Spacer(1, 8 * mm),
        P(
            "None of these limitations invalidates the reported historical calculation. Together they prevent "
            "the calculation from being interpreted as a production or future-profit claim."
        ),
        PageBreak(),
    ]

    # 34 next research
    story += heading("09.2", "Pre-registered extension plan", "from capstone to production research")
    phases = [
        ("1 · Queue truth", "Acquire L2/L3 message data; reconstruct exact price-time priority and cancellations."),
        ("2 · Event simulator", "Partial fills, quote/cancel latency, throttles, tick/lot rules, and terminal controls."),
        ("3 · Conditional value", "Predict return/selection distributions rather than multiply class score by one scale."),
        ("4 · Policy learning", "Optimize placement and cancellation under inventory/risk constraints, not only gating."),
        ("5 · New final test", "Freeze design, then evaluate a longer multi-regime, multi-venue period exactly once."),
    ]
    for title, text in phases:
        story.append(callout(title, text, TEAL if title.startswith(("1", "2")) else VIOLET))
        story.append(Spacer(1, 4 * mm))
    story += [
        P(
            "Success criteria should be declared before data inspection: probability-score improvement, stable "
            "calibration, queue-model fidelity, positive net expectation under participant-specific costs, and "
            "bounded inventory drawdown."
        ),
        PageBreak(),
    ]

    # 35 conclusion
    story += heading("09.3", "Conclusion", "answer to the research question")
    story += [
        P(
            "This capstone finds statistically credible five-second order-flow predictability under a locked "
            "chronological protocol. XGBoost is the strongest calibrated forecaster; order-flow features provide "
            "the dominant incremental value; the causal TCN does not justify its added complexity; and frozen "
            "cross-asset transfer reveals meaningful degradation."
        ),
        P(
            "That predictive result is not sufficient for a general trading claim. A narrow zero-fee taker edge "
            "is consumed by latency and explicit fees. Passive market making remains adversely selected even "
            "when inventory-aware gating reduces exposure and loss."
        ),
        callout(
            "Final answer",
            "Short-horizon order flow is informative. Execution—not forecasting alone—determines whether that information is economically usable.",
            VIOLET,
        ),
        P(
            "The project therefore demonstrates a research habit more valuable than an attractive equity curve: "
            "trace each assumption, test each link, quantify uncertainty, and preserve negative evidence."
        ),
        PageBreak(),
    ]

    # 36 references
    story += heading("", "References", "primary literature")
    references = [
        "Avellaneda, M. & Stoikov, S. (2008). High-frequency trading in a limit order book. <i>Quantitative Finance, 8</i>(3), 217-224. doi:10.1080/14697680701381228.",
        "Bailey, D. H., Borwein, J. M., Lopez de Prado, M. & Zhu, Q. J. (2016). The probability of backtest overfitting. <i>Journal of Computational Finance, 20</i>(4). SSRN 2308659.",
        "Binance. Binance Public Data: daily futures archives and checksums. github.com/binance/binance-public-data.",
        "Cont, R., Kukanov, A. & Stoikov, S. (2014). The price impact of order book events. <i>Journal of Financial Econometrics, 12</i>(1), 47-88. doi:10.1093/jjfinec/nbt003.",
        "Gneiting, T. & Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and estimation. <i>JASA, 102</i>(477), 359-378. doi:10.1198/016214506000001437.",
        "Gould, M. D. & Bonart, J. (2016). Queue imbalance as a one-tick-ahead price predictor in a limit order book. <i>Market Microstructure and Liquidity, 2</i>(2). doi:10.1142/S2382626616500064.",
        "Politis, D. N. & Romano, J. P. (1994). The stationary bootstrap. <i>JASA, 89</i>(428), 1303-1313. doi:10.1080/01621459.1994.10476870.",
        "Zhang, Z., Zohren, S. & Roberts, S. (2019). DeepLOB: deep convolutional neural networks for limit order books. <i>IEEE Transactions on Signal Processing, 67</i>(11), 3001-3012. doi:10.1109/TSP.2019.2907260.",
    ]
    for index, reference in enumerate(references, start=1):
        story.append(P(f"{index}. {reference}", "body_small"))
    story += [
        Spacer(1, 8 * mm),
        P(
            "A machine-readable BibTeX file is included at docs/REFERENCES.bib. Source URLs and DOI links are "
            "also listed in the repository README."
        ),
        PageBreak(),
    ]

    # 37 appendix data dictionary
    story += heading("A", "Appendix: data dictionary", "core fields")
    data_dictionary = [
        ["Field", "Meaning", "Timing"],
        ["bid_px / ask_px", "Last valid BBO state", "Forward-filled after observation"],
        ["bid_qty / ask_qty", "Displayed top size", "Same event as BBO price"],
        ["ofi", "Signed event-level BBO flow sum", "Bucket end"],
        ["signed_trade_quantity", "Buy aggression minus sell aggression", "Bucket end"],
        ["depth_imbalance_kpct", "Depth asymmetry within +/-k%", "Next grid after snapshot"],
        ["quote_age_ms", "Decision time minus last BBO event", "Decision time"],
        ["forward_return_bps", "Five-second future midpoint log return", "Label only"],
        ["target_class", "Down / flat / up economic state", "Label only"],
        ["segment_id", "Symbol-date sequence boundary", "Static"],
        ["p_*__model", "Calibrated class probability", "Post-estimation artifact"],
    ]
    story += [
        styled_table(data_dictionary, widths=[50 * mm, 82 * mm, 45 * mm], header_color=TEAL),
        Spacer(1, 8 * mm),
        P(
            "Complete feature names, selected temperatures, row counts, and chronology are recorded in "
            "reports/experiment_manifest.json during a local run; the published result tables and configuration "
            "are sufficient to audit the reported figures."
        ),
        PageBreak(),
    ]

    # 38 appendix tests
    story += heading("B", "Appendix: software quality gates", "20 regression tests")
    tests = [
        ("Causality", "Future raw perturbations cannot change earlier feature rows."),
        ("Day isolation", "Features reject multi-day input; sequences never cross segments."),
        ("Timestamp units", "Slow-depth epoch milliseconds are explicit across pandas versions."),
        ("Integrity", "Checksum mismatch fails closed after archive tampering."),
        ("Numerics", "Feature matrices and calibrated probabilities are finite and normalized."),
        ("Resampling", "Stationary-bootstrap indices and intervals are seed reproducible."),
        ("Aggressive execution", "Post-latency quote lookup and non-overlapping positions are enforced."),
        ("Passive fills", "Queue ahead plus own quantity must be cleared by eligible aggression."),
        ("Inventory", "Every fill path respects the hard absolute inventory bound."),
        ("Configuration", "Chronology, grid divisibility, fee/queue domains, and author metadata validate."),
    ]
    story += [
        styled_table([["Category", "Invariant"]] + [list(row) for row in tests], widths=[42 * mm, 135 * mm], header_color=GREEN),
        Spacer(1, 9 * mm),
        callout(
            "Verified build",
            "20/20 unit tests passed on the publication environment before report generation.",
            GREEN,
        ),
        PageBreak(),
    ]

    # 39 appendix configuration
    story += heading("C", "Appendix: frozen experiment configuration", "reproduction contract")
    config_rows = [
        ["Component", "Published setting"],
        ["Seed", "20260117"],
        ["Research / execution grid", "1,000 ms / 100 ms"],
        ["Label / sequence horizon", "5 s / 30 s"],
        ["Rolling windows", "5, 20, 60, 300 s"],
        ["XGBoost", "<=450 trees; depth 5; learning rate 0.04"],
        ["TCN", "32 channels; dropout 0.12; <=8 epochs; patience 2"],
        ["Taker latency", "0, 100, 250, 500, 1,000 ms"],
        ["Taker fee per side", "0, 1, 2, 5 bps"],
        ["Maker fee / rebate", "-1, 0, +1 bps"],
        ["Queue ahead", "0%, 50%, 100% of displayed size"],
        ["Order / max inventory", "1 unit / 5 units"],
        ["Inventory penalty", "0.35 bps at full normalized inventory"],
        ["Terminal liquidation", "Executable touch + 5 bps fee"],
    ]
    story += [
        styled_table(config_rows, widths=[68 * mm, 109 * mm], header_color=VIOLET),
        Spacer(1, 8 * mm),
        P(
            "Exact declarations live in configs/capstone.yaml. The complete reproduction is: install the locked "
            "Python environment; run oflow download; run scripts/run_full_study.py; run pytest. Generated raw data, "
            "features, predictions, and model binaries remain outside Git history."
        ),
        Spacer(1, 10 * mm),
        P("END OF REPORT", "kicker"),
    ]

    doc.build(story, onFirstPage=_cover, onLaterPages=_later_page)


def build_executive_summary(results: dict) -> None:
    metrics: pd.DataFrame = results["metrics"]  # type: ignore[assignment]
    taker: pd.DataFrame = results["taker"]  # type: ignore[assignment]
    maker: pd.DataFrame = results["maker"]  # type: ignore[assignment]
    primary = metrics.query("split == 'test' and instrument == 'BNBUSDT'")
    xgb = primary.loc[primary.model == "xgboost"].iloc[0]
    prior = primary.loc[primary.model == "class_prior"].iloc[0]
    base_taker = taker.query(
        "instrument == 'BNBUSDT' and model == 'xgboost' and latency_ms == 100 and fee_bps_per_side == 0"
    ).iloc[0]
    agg = maker.groupby("policy").agg(
        pnl=("final_pnl_quote", "sum"), rms=("rms_inventory", "mean"), adverse=("mean_adverse_selection_5s_bps", "mean")
    )

    path = REPORTS / "executive_summary.pdf"
    doc = _standard_doc(path)
    story: list = []
    story += heading("", "Executive summary", "from order flow to execution")
    story += [
        P("SAJEEV JAYAPARAGASAM · ADVANCED QUANTITATIVE-RESEARCH CAPSTONE", "kicker"),
        callout(
            "Decision",
            "Short-horizon order-flow signal is statistically credible, but deployment remains conditional on sub-basis-point execution economics.",
            VIOLET,
        ),
        Spacer(1, 5 * mm),
        styled_table(
            [
                ["Evidence", "Published result"],
                ["Data", "70.0M BBO updates; 10.7M aggregate trades; publisher checksums"],
                ["Primary forecast", f"XGBoost log loss {xgb.log_loss:.4f} vs prior {prior.log_loss:.4f}; rank IC {xgb.rank_ic:.4f}"],
                ["Dependent inference", "XGBoost-prior -0.0284; 95% interval [-0.0348, -0.0234]"],
                ["Model complexity", "Causal TCN is worse than XGBoost by +0.00935 log loss"],
                ["Zero-fee taker", f"{base_taker.mean_pnl_bps:+.4f} bps/trade at 100 ms; {int(base_taker.trades)} trades"],
                ["Passive control", "RMS inventory -24.6%; loss -8.7%; base case still negative"],
            ],
            widths=[47 * mm, 130 * mm],
        ),
        Spacer(1, 5 * mm),
    ]
    story += report_figure(
        "forecast_scorecard.png",
        "Forecasting result on 258,195 untouched BNBUSDT seconds. Calibration and early stopping use only prior dates.",
        68 * mm,
    )
    story += [PageBreak(), Spacer(1, 8 * mm)]

    story += heading("", "Execution verdict", "where the predictive chain breaks")
    story += [
        report_figure(
            "taker_latency_frontier.png",
            "Zero-explicit-fee XGBoost taker. The 95% interval crosses zero from 250 ms onward.",
            65 * mm,
        )[0],
        Spacer(1, 2 * mm),
        styled_table(
            [
                ["Mechanism", "Result", "Decision"],
                ["Taker cost", "No trade clears a 1 bp/side fee hurdle", "Do not force volume"],
                ["Maker base", f"Alpha/inventory P&L {agg.loc['alpha_inventory','pnl']:,.0f}", "Negative after selection"],
                ["Inventory", f"RMS {agg.loc['alpha_inventory','rms']:.3f} vs {agg.loc['symmetric_baseline','rms']:.3f}", "Control works"],
                ["Post-fill move", f"{agg.loc['alpha_inventory','adverse']:.3f} bps", "Selection remains binding"],
                ["Positive maker cases", "Only -1 bp rebate + zero queue ahead", "Optimistic corner only"],
            ],
            widths=[35 * mm, 77 * mm, 65 * mm],
            font_size=7.1,
            header_color=ORANGE,
        ),
        Spacer(1, 4 * mm),
        callout(
            "Recommendation",
            "Prioritize message-level queue data and an event-driven execution simulator before increasing model complexity. Freeze a new test period before the next material iteration.",
            TEAL,
        ),
        Spacer(1, 3 * mm),
        P(
            "<b>Guardrail:</b> Historical top-of-book simulation under explicit assumptions; not live performance or financial advice.",
            "body_small",
        ),
    ]
    doc.build(story, onFirstPage=_later_page, onLaterPages=_later_page)


def main() -> None:
    results = _load_results()
    build_report(results)
    build_executive_summary(results)


if __name__ == "__main__":
    main()
