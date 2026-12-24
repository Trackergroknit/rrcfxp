import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(scriptDir, "..");
const taskRoot = path.resolve(repoRoot, "..", "..");
const workDir = path.join(taskRoot, "work", "presentation");
const figureDir = path.join(repoRoot, "reports", "figures");

const artifactEntry = process.env.ARTIFACT_TOOL_ENTRY;
const artifactSpecifier = artifactEntry
  ? pathToFileURL(path.resolve(artifactEntry)).href
  : "@oai/artifact-tool";
const { Presentation, PresentationFile } = await import(artifactSpecifier);

const W = 1280;
const H = 720;
const FONT = "Arial";
const C = {
  navy: "#071826",
  ink: "#101927",
  muted: "#59687A",
  soft: "#EEF3F7",
  panel: "#F5F7FA",
  rule: "#D5DEE7",
  white: "#FFFFFF",
  teal: "#11B7A3",
  cyan: "#17A8E3",
  violet: "#785EF0",
  magenta: "#E84A8A",
  orange: "#FF9B42",
  red: "#D9505B",
  green: "#2BAE75",
  paleTeal: "#DDF6F1",
  paleViolet: "#ECE8FF",
  paleOrange: "#FFF0DE",
  paleRed: "#FCE7E9",
};

let objectIndex = 0;
function objectName(prefix) {
  objectIndex += 1;
  return `${prefix}-${String(objectIndex).padStart(3, "0")}`;
}

function addShape(slide, { x, y, w, h, fill = "none", line = "none", lineWidth = 0, radius = 0, geometry = "rect", name = "shape" }) {
  return slide.shapes.add({
    geometry,
    name: objectName(name),
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: line, width: lineWidth },
    ...(radius && ["rect", "textbox", "roundRect"].includes(geometry) ? { borderRadius: radius } : {}),
  });
}

function addText(slide, text, { x, y, w, h, size = 22, color = C.ink, bold = false, align = "left", valign = "top", name = "text", fill = "none", line = "none", lineWidth = 0, radius = 0, margin = 0 }) {
  const box = slide.shapes.add({
    geometry: radius ? "roundRect" : "textbox",
    name: objectName(name),
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: "solid", fill: line, width: lineWidth },
    ...(radius ? { borderRadius: radius } : {}),
  });
  box.text = text;
  box.text.style = {
    fontSize: size,
    typeface: FONT,
    bold,
    color,
    alignment: align,
    verticalAlignment: valign,
    marginLeft: margin,
    marginRight: margin,
    marginTop: margin,
    marginBottom: margin,
  };
  return box;
}

function addLine(slide, x, y, w, color = C.rule, width = 1) {
  return addShape(slide, { x, y, w, h: 0, fill: "none", line: color, lineWidth: width, geometry: "straightConnector1", name: "rule" });
}

function addFooter(slide, page, section = "QUANTITATIVE RESEARCH CAPSTONE") {
  addText(slide, `SAJEEV JAYAPARAGASAM  ·  ${section}`, {
    x: 58, y: 672, w: 720, h: 18, size: 11, color: C.muted, bold: true, name: "footer-label",
  });
  addText(slide, String(page).padStart(2, "0"), {
    x: 1170, y: 668, w: 52, h: 22, size: 12, color: C.muted, bold: true, align: "right", name: "page-number",
  });
}

function addHeader(slide, title, page, kicker = "RESEARCH EVIDENCE", titleSize = 46) {
  slide.background.fill = C.white;
  addText(slide, title, { x: 58, y: 58, w: 1164, h: 58, size: titleSize, color: C.ink, bold: true, name: "slide-title" });
  addText(slide, kicker, { x: 58, y: 34, w: 420, h: 20, size: 12, color: C.teal, bold: true, name: "kicker" });
  addLine(slide, 58, 126, 1164, C.rule, 1);
  addFooter(slide, page);
}

function addNotes(slide, talkTrack, sources) {
  const notes = `${talkTrack}\n\n[Sources]\n${sources.map((source) => `- ${source}`).join("\n")}`;
  slide.speakerNotes.textFrame.setText(notes);
  slide.speakerNotes.setVisible(true);
}

async function imageBytes(filename) {
  return fs.readFile(path.join(figureDir, filename));
}

async function addFigure(slide, filename, { x, y, w, h, alt, fill = C.white, border = C.rule, radius = 10 }) {
  addShape(slide, { x, y, w, h, fill, line: border, lineWidth: 1, radius, geometry: "roundRect", name: "figure-frame" });
  slide.images.add({
    blob: await imageBytes(filename),
    contentType: "image/png",
    alt,
    fit: "contain",
    position: { left: x + 8, top: y + 8, width: w - 16, height: h - 16 },
  });
}

function addMetric(slide, { x, y, w, h, value, label, detail, accent = C.teal, pale = C.paleTeal }) {
  addShape(slide, { x, y, w, h, fill: pale, line: "none", lineWidth: 0, radius: 10, geometry: "roundRect", name: "metric-panel" });
  addShape(slide, { x, y, w: 8, h, fill: accent, line: "none", lineWidth: 0, radius: 4, geometry: "roundRect", name: "metric-accent" });
  if (h < 160) {
    addText(slide, value, { x: x + 28, y: y + 10, w: w - 46, h: 48, size: 36, color: accent, bold: true, name: "metric-value" });
    addText(slide, label, { x: x + 28, y: y + 63, w: w - 46, h: 28, size: 17, color: C.ink, bold: true, name: "metric-label" });
    return;
  }
  addText(slide, value, { x: x + 28, y: y + 23, w: w - 46, h: 62, size: 44, color: accent, bold: true, name: "metric-value" });
  addText(slide, label, { x: x + 28, y: y + 93, w: w - 46, h: 35, size: 20, color: C.ink, bold: true, name: "metric-label" });
  addText(slide, detail, { x: x + 28, y: y + 137, w: w - 46, h: h - 157, size: 16, color: C.muted, name: "metric-detail" });
}

function addPill(slide, text, x, y, w, fill, color = C.ink) {
  addText(slide, text, { x, y, w, h: 34, size: 14, color, bold: true, align: "center", valign: "middle", fill, line: "none", radius: 17, margin: 4, name: "pill" });
}

function addCallout(slide, { x, y, w, h, eyebrow, headline, body, accent = C.teal, fill = C.panel }) {
  addShape(slide, { x, y, w, h, fill, line: "none", lineWidth: 0, radius: 10, geometry: "roundRect", name: "callout" });
  addShape(slide, { x, y, w: 7, h, fill: accent, line: "none", lineWidth: 0, radius: 4, geometry: "roundRect", name: "callout-accent" });
  if (h < 150) {
    addText(slide, eyebrow, { x: x + 25, y: y + 14, w: w - 45, h: 18, size: 11, color: accent, bold: true, name: "callout-eyebrow" });
    addText(slide, headline, { x: x + 25, y: y + 39, w: w - 45, h: body ? 31 : h - 50, size: 24, color: C.ink, bold: true, name: "callout-headline" });
    if (body) addText(slide, body, { x: x + 25, y: y + 76, w: w - 45, h: h - 86, size: 14, color: C.muted, name: "callout-body" });
    return;
  }
  addText(slide, eyebrow, { x: x + 25, y: y + 20, w: w - 45, h: 20, size: 12, color: accent, bold: true, name: "callout-eyebrow" });
  addText(slide, headline, { x: x + 25, y: y + 49, w: w - 45, h: 55, size: 30, color: C.ink, bold: true, name: "callout-headline" });
  addText(slide, body, { x: x + 25, y: y + 112, w: w - 45, h: h - 132, size: 17, color: C.muted, name: "callout-body" });
}

function addTable(slide, { x, y, widths, rowHeight, headers, rows, formats = [] }) {
  const total = widths.reduce((a, b) => a + b, 0);
  addShape(slide, { x, y, w: total, h: rowHeight, fill: C.navy, line: C.navy, lineWidth: 1, name: "table-header" });
  let colX = x;
  headers.forEach((header, index) => {
    addText(slide, header, { x: colX + 10, y: y + 3, w: widths[index] - 20, h: rowHeight - 6, size: 15, color: C.white, bold: true, align: formats[index] ?? "left", valign: "middle", name: "table-header-text" });
    colX += widths[index];
  });
  rows.forEach((row, rowIndex) => {
    const rowY = y + rowHeight * (rowIndex + 1);
    addShape(slide, { x, y: rowY, w: total, h: rowHeight, fill: rowIndex % 2 === 0 ? C.white : C.panel, line: C.rule, lineWidth: 1, name: "table-row" });
    let cellX = x;
    row.forEach((cell, colIndex) => {
      addText(slide, String(cell), { x: cellX + 10, y: rowY + 3, w: widths[colIndex] - 20, h: rowHeight - 6, size: 15, color: C.ink, bold: colIndex === 0, align: formats[colIndex] ?? "left", valign: "middle", name: "table-cell" });
      cellX += widths[colIndex];
    });
  });
}

async function buildDeck() {
  await fs.mkdir(workDir, { recursive: true });
  const deck = Presentation.create({ slideSize: { width: W, height: H } });

  // 01 — cover (text/image split adapted into an order-book field)
  {
    const slide = deck.slides.add();
    slide.background.fill = C.navy;
    addText(slide, "ADVANCED QUANTITATIVE RESEARCH CAPSTONE", { x: 62, y: 58, w: 550, h: 24, size: 13, color: C.teal, bold: true, name: "cover-kicker" });
    addText(slide, "From Order Flow\nto Execution", { x: 62, y: 132, w: 570, h: 180, size: 64, color: C.white, bold: true, name: "cover-title" });
    addText(slide, "Machine learning, causal validation, latency-aware taker simulation, and inventory-aware market making.", { x: 66, y: 346, w: 520, h: 106, size: 23, color: "#BDD0DE", name: "cover-subtitle" });
    addText(slide, "SAJEEV JAYAPARAGASAM", { x: 66, y: 578, w: 430, h: 30, size: 18, color: C.white, bold: true, name: "author" });
    addText(slide, "BNBUSDT primary study  ·  SOLUSDT frozen transfer  ·  January 2024", { x: 66, y: 618, w: 570, h: 24, size: 13, color: "#8FA9BA", name: "cover-detail" });
    addShape(slide, { x: 690, y: 62, w: 526, h: 590, fill: "#0C2537", line: "#214153", lineWidth: 1, radius: 14, geometry: "roundRect", name: "orderbook-field" });
    addText(slide, "ASK", { x: 721, y: 91, w: 70, h: 22, size: 12, color: C.magenta, bold: true, name: "ask-label" });
    addText(slide, "BID", { x: 1114, y: 91, w: 70, h: 22, size: 12, color: C.teal, bold: true, align: "right", name: "bid-label" });
    const levels = [0.34, 0.48, 0.59, 0.72, 0.86, 1.0, 0.92, 0.76, 0.60, 0.43];
    levels.forEach((fraction, i) => {
      const yy = 132 + i * 42;
      const width = 185 * fraction;
      addShape(slide, { x: 954 - width, y: yy, w: width, h: 13, fill: i < 5 ? C.magenta : "#B74479", line: "none", radius: 6, geometry: "roundRect", name: "ask-depth" });
      addShape(slide, { x: 968, y: yy, w: width, h: 13, fill: i < 5 ? C.teal : "#0C8E83", line: "none", radius: 6, geometry: "roundRect", name: "bid-depth" });
    });
    addShape(slide, { x: 961, y: 124, w: 0, h: 420, fill: "none", line: "#476477", lineWidth: 1, geometry: "straightConnector1", name: "mid-line" });
    addLine(slide, 721, 569, 463, "#37576A", 1);
    addText(slide, "A probabilistic signal is only valuable if it survives the market’s clock.", { x: 721, y: 590, w: 463, h: 42, size: 18, color: C.white, bold: true, name: "cover-thesis" });
    addNotes(slide, "Open with the research tension: this is not a price-prediction demo. The study asks whether a causal order-flow signal remains economically useful after execution assumptions are made explicit.", [
      "Project scope and results: reports/capstone_report.pdf",
      "Binance public market-data archive: https://data.binance.vision/",
    ]);
  }

  // 02 — headline thesis (three large metrics)
  {
    const slide = deck.slides.add();
    addHeader(slide, "Forecast skill is real; trading edge is fragile", 2, "EXECUTIVE THESIS", 46);
    addText(slide, "A locked chronological test separates the statistical question from the deployment question.", { x: 58, y: 149, w: 1050, h: 35, size: 22, color: C.muted, name: "thesis-intro" });
    addMetric(slide, { x: 58, y: 220, w: 354, h: 285, value: "0.162", label: "test rank IC", detail: "XGBoost leads the model ladder on the primary 5-second target.", accent: C.violet, pale: C.paleViolet });
    addMetric(slide, { x: 463, y: 220, w: 354, h: 285, value: "+0.215", label: "bps / taker trade", detail: "At 100 ms and zero fees. The edge fades as latency rises.", accent: C.teal, pale: C.paleTeal });
    addMetric(slide, { x: 868, y: 220, w: 354, h: 285, value: "0 / 60", label: "non-rebate cases profitable", detail: "Queue position and adverse selection dominate the passive result.", accent: C.orange, pale: C.paleOrange });
    addText(slide, "Research conclusion", { x: 58, y: 546, w: 190, h: 22, size: 13, color: C.teal, bold: true, name: "conclusion-label" });
    addText(slide, "The project identifies a decision boundary—not a flattering backtest headline.", { x: 58, y: 575, w: 1020, h: 48, size: 28, color: C.ink, bold: true, name: "conclusion" });
    addNotes(slide, "State all three conclusions before discussing method. The signal is statistically credible, the taker opportunity is narrow, and the passive strategy is not profitable under ordinary assumptions.", [
      "reports/tables/forecast_metrics.csv",
      "reports/tables/taker_sensitivity.csv",
      "reports/tables/market_maker_sensitivity.csv",
    ]);
  }

  // 03 — end-to-end question
  {
    const slide = deck.slides.add();
    addHeader(slide, "One test spans signal, execution, and risk", 3, "RESEARCH QUESTION", 46);
    addText(slide, "Can top-of-book order flow forecast the next 5 seconds—and does that forecast remain useful after costs, latency, queue position, and inventory are modeled?", { x: 58, y: 148, w: 1160, h: 64, size: 22, color: C.muted, name: "research-question" });
    await addFigure(slide, "research_architecture.png", { x: 58, y: 234, w: 1164, h: 373, alt: "End-to-end causal research architecture from raw events through signal, validation, and execution." });
    addPill(slide, "PREDICT", 58, 622, 135, C.paleViolet, C.violet);
    addPill(slide, "CALIBRATE", 210, 622, 145, C.soft, C.ink);
    addPill(slide, "EXECUTE", 372, 622, 135, C.paleTeal, C.teal);
    addPill(slide, "STRESS", 524, 622, 120, C.paleOrange, C.orange);
    addNotes(slide, "Walk left to right. Every stage consumes only information available at its event time, and every trading result is conditioned on a declared execution model.", [
      "reports/figures/research_architecture.png",
      "Cont, Kukanov & Stoikov (2014): https://doi.org/10.1093/jjfinec/nbt003",
    ]);
  }

  // 04 — chronological protocol (timeline)
  {
    const slide = deck.slides.add();
    addHeader(slide, "Time is the first line of defense", 4, "DATA & VALIDATION", 46);
    addText(slide, "Training, tuning, testing, and transfer are separated before any model is evaluated.", { x: 58, y: 148, w: 1030, h: 34, size: 22, color: C.muted, name: "protocol-intro" });
    const x0 = 88; const x1 = 1168; const yLine = 330;
    addLine(slide, x0, yLine, x1 - x0, C.ink, 2);
    const milestones = [
      { x: 110, boxX: 110, boxW: 250, date: "02–06 JAN", title: "Train", body: "Feature scaling, model fitting, class priors", color: C.violet, align: "left" },
      { x: 455, boxX: 455, boxW: 240, date: "07–08 JAN", title: "Validate", body: "Hyperparameters, calibration, trade thresholds", color: C.cyan, align: "left" },
      { x: 800, boxX: 800, boxW: 185, date: "09–11 JAN", title: "Lock test", body: "BNBUSDT evaluation; no retuning", color: C.teal, align: "left" },
      { x: 1110, boxX: 1018, boxW: 150, date: "09–11 JAN", title: "Transfer", body: "Frozen pipeline on SOLUSDT", color: C.orange, align: "right" },
    ];
    milestones.forEach((m) => {
      addShape(slide, { x: m.x, y: yLine - 9, w: 18, h: 18, fill: m.color, line: C.white, lineWidth: 3, radius: 9, geometry: "ellipse", name: "timeline-node" });
      addText(slide, m.date, { x: m.boxX, y: 272, w: m.boxW, h: 24, size: 13, color: m.color, bold: true, align: m.align, name: "timeline-date" });
      addText(slide, m.title, { x: m.boxX, y: 368, w: m.boxW, h: 34, size: 25, color: C.ink, bold: true, align: m.align, name: "timeline-title" });
      addText(slide, m.body, { x: m.boxX, y: 414, w: m.boxW, h: 74, size: 16, color: C.muted, align: m.align, name: "timeline-body" });
    });
    addMetric(slide, { x: 58, y: 530, w: 350, h: 108, value: "70.0M", label: "BBO events", detail: "", accent: C.violet, pale: C.paleViolet });
    addMetric(slide, { x: 465, y: 530, w: 350, h: 108, value: "10.7M", label: "aggregate trades", detail: "", accent: C.cyan, pale: "#E5F5FB" });
    addMetric(slide, { x: 872, y: 530, w: 350, h: 108, value: "1.12M", label: "feature rows", detail: "", accent: C.teal, pale: C.paleTeal });
    addNotes(slide, "Emphasize that dates—not shuffled rows—define the split. All scaling, model fitting, calibration, and threshold selection stop before the test window.", [
      "reports/tables/data_quality.csv",
      "configs/capstone.yaml",
      "Binance archive: https://data.binance.vision/",
    ]);
  }

  // 05 — causal label design
  {
    const slide = deck.slides.add();
    addHeader(slide, "Labels are causal—and economically meaningful", 5, "FEATURE ENGINEERING", 44);
    addCallout(slide, { x: 58, y: 157, w: 400, h: 195, eyebrow: "THREE-CLASS TARGET", headline: "Down  ·  Flat  ·  Up", body: "The 5-second log mid-price return is compared with ± half the prevailing spread in basis points.", accent: C.violet, fill: C.paleViolet });
    addText(slide, "r₅(t)=10⁴·ln[m(t+5s)/m(t)]\ny(t)=class[r₅(t); ±½·spread_bps(t)]", { x: 70, y: 372, w: 380, h: 76, size: 20, color: C.ink, bold: true, align: "center", valign: "middle", fill: C.panel, line: C.rule, lineWidth: 1, radius: 8, margin: 10, name: "label-equation" });
    addText(slide, "Causal clock", { x: 58, y: 475, w: 150, h: 26, size: 15, color: C.teal, bold: true, name: "clock-label" });
    addText(slide, "Quote, trade, and depth events are sorted by exchange timestamp; features at t never see t + ε.", { x: 58, y: 508, w: 400, h: 95, size: 19, color: C.muted, name: "clock-copy" });
    await addFigure(slide, "label_distribution.png", { x: 498, y: 157, w: 724, h: 457, alt: "Label distribution across train, validation, test, and transfer splits." });
    addNotes(slide, "Explain why the half-spread decision band keeps tiny price revisions in the flat class as liquidity changes. The implementation audits event monotonicity, crossed quotes, sizes, and daily coverage before feature construction.", [
      "src/oflow/features.py",
      "reports/tables/data_quality.csv",
      "reports/figures/label_distribution.png",
    ]);
  }

  // 06 — model ladder
  {
    const slide = deck.slides.add();
    addHeader(slide, "Complexity earns no free pass", 6, "MODEL LADDER", 46);
    addText(slide, "Every additional modeling assumption must beat a simpler, calibrated alternative on the same locked chronology.", { x: 58, y: 148, w: 1120, h: 36, size: 22, color: C.muted, name: "ladder-intro" });
    const models = [
      { x: 58, n: "01", title: "Class prior", body: "No-feature probability baseline", color: C.muted, fill: C.soft },
      { x: 286, n: "02", title: "Queue logit", body: "Imbalance-only linear test", color: C.cyan, fill: "#E5F5FB" },
      { x: 514, n: "03", title: "Full logit", body: "Regularized linear benchmark", color: C.teal, fill: C.paleTeal },
      { x: 742, n: "04", title: "XGBoost", body: "Nonlinear tabular interactions", color: C.violet, fill: C.paleViolet },
      { x: 970, n: "05", title: "Causal TCN", body: "30-second temporal context", color: C.magenta, fill: "#FBE5EF" },
    ];
    models.forEach((m, i) => {
      addShape(slide, { x: m.x, y: 236, w: 196, h: 230, fill: m.fill, line: "none", radius: 10, geometry: "roundRect", name: "model-panel" });
      addText(slide, m.n, { x: m.x + 19, y: 258, w: 52, h: 26, size: 14, color: m.color, bold: true, name: "model-number" });
      addText(slide, m.title, { x: m.x + 19, y: 317, w: 158, h: 53, size: 24, color: C.ink, bold: true, name: "model-title" });
      addText(slide, m.body, { x: m.x + 19, y: 390, w: 158, h: 55, size: 16, color: C.muted, name: "model-body" });
      if (i < models.length - 1) addText(slide, "→", { x: m.x + 197, y: 324, w: 31, h: 34, size: 24, color: C.rule, bold: true, align: "center", name: "model-arrow" });
    });
    addCallout(slide, { x: 58, y: 510, w: 1164, h: 118, eyebrow: "CALIBRATION DISCIPLINE", headline: "Temperature scaling uses validation only", body: "Model selection, probability calibration, and strategy thresholds are all frozen before the primary test and cross-asset transfer.", accent: C.orange, fill: C.paleOrange });
    addNotes(slide, "The causal TCN is included to test whether sequence depth adds value—not because neural networks are assumed to win. Temperature scaling is fit only on validation predictions.", [
      "src/oflow/models.py",
      "src/oflow/tcn.py",
      "Gneiting & Raftery (2007): https://doi.org/10.1198/016214506000001437",
      "Zhang, Zohren & Roberts (2019): https://doi.org/10.1109/TSP.2019.2907260",
    ]);
  }

  // 07 — forecast scorecard (chart with interpretation rail)
  {
    const slide = deck.slides.add();
    addHeader(slide, "Boosted trees win the locked test", 7, "PRIMARY RESULT", 46);
    await addFigure(slide, "forecast_scorecard.png", { x: 58, y: 150, w: 780, h: 474, alt: "Primary test model scorecard across proper loss, classification, correlation, and calibration metrics." });
    addCallout(slide, { x: 870, y: 150, w: 352, h: 214, eyebrow: "PAIRED BLOCK BOOTSTRAP", headline: "−0.0284", body: "log-loss difference vs class prior\n95% CI  [−0.0348, −0.0234]", accent: C.violet, fill: C.paleViolet });
    addCallout(slide, { x: 870, y: 388, w: 352, h: 236, eyebrow: "COMPLEXITY CHECK", headline: "TCN does not win", body: "TCN − XGBoost log loss = +0.00935\n95% CI  [+0.00711, +0.01189]", accent: C.magenta, fill: "#FBE5EF" });
    addNotes(slide, "Lead with log loss because the output is probabilistic. The block bootstrap respects local dependence. XGBoost beats both the prior and full logistic model; the TCN is statistically worse than XGBoost here.", [
      "reports/figures/forecast_scorecard.png",
      "reports/tables/forecast_metrics.csv",
      "reports/tables/paired_bootstrap_comparisons.csv",
      "Politis & Romano (1994): https://doi.org/10.1080/01621459.1994.10476870",
    ]);
  }

  // 08 — ablation
  {
    const slide = deck.slides.add();
    addHeader(slide, "Order flow carries most of the signal", 8, "INTERPRETABILITY", 46);
    await addFigure(slide, "feature_ablations.png", { x: 58, y: 154, w: 760, h: 470, alt: "Feature-family ablation losses for the XGBoost model." });
    addCallout(slide, { x: 852, y: 154, w: 370, h: 216, eyebrow: "REMOVE ORDER FLOW", headline: "+0.0241", body: "test log loss deterioration—the largest feature-family penalty.", accent: C.teal, fill: C.paleTeal });
    addText(slide, "What survives scrutiny", { x: 852, y: 408, w: 330, h: 30, size: 24, color: C.ink, bold: true, name: "ablation-heading" });
    addText(slide, "• Signed trade flow\n• Queue imbalance\n• Spread and microprice\n• Short-horizon state changes", { x: 852, y: 458, w: 340, h: 145, size: 19, color: C.muted, name: "ablation-list" });
    addNotes(slide, "Ablations are more defensible than a single feature-importance ranking. Removing order-flow features causes the largest degradation; liquidity, price/volatility, and clock families contribute less.", [
      "reports/figures/feature_ablations.png",
      "reports/tables/feature_ablations.csv",
      "Gould & Bonart (2016): https://doi.org/10.1142/S2382626616500064",
    ]);
  }

  // 09 — transfer
  {
    const slide = deck.slides.add();
    addHeader(slide, "Transfer works, but base rates change", 9, "ROBUSTNESS", 46);
    await addFigure(slide, "cross_asset_transfer.png", { x: 58, y: 153, w: 778, h: 471, alt: "Frozen BNB-trained models evaluated on SOLUSDT without retuning." });
    addCallout(slide, { x: 870, y: 153, w: 352, h: 205, eyebrow: "FROZEN SOLUSDT", headline: "0.8244 loss", body: "XGBoost log loss on the transfer set; rank IC = 0.0356.", accent: C.orange, fill: C.paleOrange });
    addCallout(slide, { x: 870, y: 382, w: 352, h: 242, eyebrow: "INTERPRET WITH CARE", headline: "Loss is not portable", body: "The SOL class mix is much flatter. Lower loss does not imply stronger directional information; rank IC is the cleaner cross-asset comparison.", accent: C.cyan, fill: "#E5F5FB" });
    addNotes(slide, "The full pipeline is frozen before applying it to SOLUSDT. Because class frequencies differ, the lower raw loss cannot be read as a stronger signal. The rank correlation is positive but materially weaker.", [
      "reports/figures/cross_asset_transfer.png",
      "reports/tables/forecast_metrics.csv",
      "configs/capstone.yaml",
    ]);
  }

  // 10 — signal decay
  {
    const slide = deck.slides.add();
    addHeader(slide, "Alpha decays on the latency clock", 10, "SIGNAL HALF-LIFE", 46);
    await addFigure(slide, "signal_decay.png", { x: 58, y: 151, w: 795, h: 473, alt: "Rank information coefficient by forecast horizon and test day." });
    addCallout(slide, { x: 886, y: 151, w: 336, h: 222, eyebrow: "WHY THIS MATTERS", headline: "Signal ≠ trade", body: "A 5-second forecasting result must be tested against millisecond delays and non-overlapping decision rules.", accent: C.violet, fill: C.paleViolet });
    addCallout(slide, { x: 886, y: 400, w: 336, h: 224, eyebrow: "DESIGN CONSEQUENCE", headline: "Model latency", body: "The simulator shifts orders, not labels, and re-prices entry at the delayed top of book.", accent: C.teal, fill: C.paleTeal });
    addNotes(slide, "The decay curve motivates the next layer. Model scores are computed at event time, while execution is shifted by explicit latency. This prevents an instantaneous-fill assumption from contaminating the trading claim.", [
      "reports/figures/signal_decay.png",
      "reports/tables/signal_decay.csv",
      "src/oflow/backtest.py",
    ]);
  }

  // 11 — taker stress
  {
    const slide = deck.slides.add();
    addHeader(slide, "The taker edge lives in a narrow window", 11, "AGGRESSIVE EXECUTION", 44);
    await addFigure(slide, "taker_cost_latency_heatmap.png", { x: 58, y: 151, w: 733, h: 475, alt: "Mean taker P and L by latency and fee assumptions." });
    addCallout(slide, { x: 824, y: 151, w: 398, h: 211, eyebrow: "BEST PLAUSIBLE TEST", headline: "+0.215 bps", body: "586 non-overlapping trades\n100 ms latency · zero explicit fee", accent: C.teal, fill: C.paleTeal });
    addCallout(slide, { x: 824, y: 386, w: 398, h: 240, eyebrow: "FRICTION FRONTIER", headline: "1 bp → abstain", body: "At fees of 1 bp per side or higher, the validation-chosen strategy finds no positive expected-value threshold and takes no trades.", accent: C.red, fill: C.paleRed });
    addNotes(slide, "This is a selective taker policy, not continuous trading. Thresholds are chosen on validation net of assumed cost, then applied unchanged. At 250 ms the confidence interval includes zero; at 1 bp per side the strategy abstains.", [
      "reports/figures/taker_cost_latency_heatmap.png",
      "reports/tables/taker_sensitivity.csv",
      "src/oflow/backtest.py",
    ]);
  }

  // 12 — inventory control
  {
    const slide = deck.slides.add();
    addHeader(slide, "Inventory control reduces—but cannot erase—damage", 12, "PASSIVE EXECUTION", 42);
    await addFigure(slide, "market_maker_equity_inventory.png", { x: 58, y: 150, w: 793, h: 475, alt: "Market-maker equity and inventory paths for symmetric and alpha-inventory policies." });
    addCallout(slide, { x: 884, y: 150, w: 338, h: 213, eyebrow: "LOSS REDUCTION", headline: "8.7%", body: "Alpha + inventory policy versus symmetric quoting at the base scenario.", accent: C.violet, fill: C.paleViolet });
    addCallout(slide, { x: 884, y: 388, w: 338, h: 237, eyebrow: "RISK REDUCTION", headline: "24.6%", body: "lower RMS inventory—while aggregate P&L remains negative because fills are adversely selected.", accent: C.teal, fill: C.paleTeal });
    addNotes(slide, "The passive strategy joins the displayed best bid and ask, estimates queue depletion from observed aggressive volume, and marks inventory to mid. Signal gating and inventory skew reduce exposure, but do not reverse adverse selection.", [
      "reports/figures/market_maker_equity_inventory.png",
      "reports/tables/market_maker_base.csv",
      "Avellaneda & Stoikov (2008): https://doi.org/10.1080/14697680701381228",
    ]);
  }

  // 13 — passive sensitivity
  {
    const slide = deck.slides.add();
    addHeader(slide, "Passive P&L is a queue-position bet", 13, "ASSUMPTION STRESS", 46);
    await addFigure(slide, "market_maker_sensitivity.png", { x: 58, y: 151, w: 765, h: 475, alt: "Market-maker P and L sensitivity to latency, fees or rebates, and initial queue fraction." });
    addCallout(slide, { x: 856, y: 151, w: 366, h: 209, eyebrow: "90 SCENARIOS", headline: "10 profitable", body: "All require a 1 bp maker rebate and zero initial queue ahead.", accent: C.orange, fill: C.paleOrange });
    addText(slide, "The uncomfortable result", { x: 856, y: 402, w: 320, h: 31, size: 24, color: C.ink, bold: true, name: "maker-heading" });
    addText(slide, "Queue assumptions dominate the story. A strategy that works only when it is first in line is not a robust market-making result.", { x: 856, y: 456, w: 340, h: 120, size: 20, color: C.muted, name: "maker-copy" });
    addPill(slide, "ADVERSE SELECTION", 856, 590, 205, C.paleRed, C.red);
    addNotes(slide, "Use this slide to demonstrate skepticism. Ninety cases span five latencies, three fee or rebate levels, and three queue fractions for each policy. Only the most optimistic queue and rebate corner is profitable.", [
      "reports/figures/market_maker_sensitivity.png",
      "reports/tables/market_maker_sensitivity.csv",
      "Gould & Bonart (2016): https://doi.org/10.1142/S2382626616500064",
    ]);
  }

  // 14 — conclusion
  {
    const slide = deck.slides.add();
    addHeader(slide, "The decision boundary is the result", 14, "CONCLUSION", 46);
    addText(slide, "A mature quant project explains both where an effect exists and where it stops being believable.", { x: 58, y: 148, w: 1120, h: 36, size: 22, color: C.muted, name: "closing-intro" });
    addMetric(slide, { x: 58, y: 218, w: 354, h: 286, value: "01", label: "Forecast", detail: "Nonlinear order-flow structure improves calibrated test probabilities.", accent: C.violet, pale: C.paleViolet });
    addMetric(slide, { x: 463, y: 218, w: 354, h: 286, value: "02", label: "Execute", detail: "A selective taker edge survives only under low latency and zero explicit fees.", accent: C.teal, pale: C.paleTeal });
    addMetric(slide, { x: 868, y: 218, w: 354, h: 286, value: "03", label: "Control risk", detail: "Inventory-aware quoting helps, but a top-of-book maker remains adversely selected.", accent: C.orange, pale: C.paleOrange });
    addText(slide, "Next research gate", { x: 58, y: 549, w: 200, h: 22, size: 13, color: C.teal, bold: true, name: "next-label" });
    addText(slide, "L2/L3 queue reconstruction → purged walk-forward tests → live paper execution", { x: 58, y: 578, w: 1110, h: 42, size: 27, color: C.ink, bold: true, name: "next-step" });
    addNotes(slide, "Close by resolving the opening tension. The work supports a forecast claim, a narrow conditional taker claim, and a negative result for simple passive quoting. The next gate is richer queue data and live paper execution—not a larger neural network.", [
      "reports/capstone_report.pdf",
      "docs/LIMITATIONS.md",
      "docs/REPRODUCIBILITY.md",
    ]);
  }

  // 15 — appendix specification
  {
    const slide = deck.slides.add();
    addHeader(slide, "Appendix | Locked experimental specification", 15, "APPENDIX A", 43);
    addTable(slide, {
      x: 58, y: 160, widths: [250, 300, 556], rowHeight: 61,
      headers: ["Component", "Locked choice", "Purpose"],
      rows: [
        ["Primary instrument", "BNBUSDT perpetual", "Liquid, event-rich primary study"],
        ["Transfer instrument", "SOLUSDT perpetual", "Frozen cross-asset robustness test"],
        ["Research / execution grid", "1 s / 100 ms", "Separate feature clock from fill clock"],
        ["Target", "5 s, three-class", "Log return with a ± half-spread flat band"],
        ["Chronology", "5 d / 2 d / 3 d", "Train / validation / test"],
        ["Uncertainty", "300 s block bootstrap", "Respect short-range time dependence"],
        ["Maker queue", "0%, 50%, 100% ahead", "Stress fill-priority assumptions"],
      ],
      formats: ["left", "left", "left"],
    });
    addNotes(slide, "Use only if the audience asks for exact design choices. The complete configuration is versioned and machine-readable.", [
      "configs/capstone.yaml",
      "reports/experiment_manifest.json",
      "docs/METHODOLOGY.md",
    ]);
  }

  // 16 — appendix scorecard
  {
    const slide = deck.slides.add();
    addHeader(slide, "Appendix | Primary test scorecard", 16, "APPENDIX B", 46);
    addTable(slide, {
      x: 58, y: 173, widths: [270, 170, 170, 170, 170, 156], rowHeight: 64,
      headers: ["Model", "Log loss ↓", "Macro F1 ↑", "Rank IC ↑", "ECE ↓", "Brier ↓"],
      rows: [
        ["Class prior", "1.0367", "0.1957", "—", "0.0201", "0.6343"],
        ["Queue logistic", "1.0844", "0.3826", "0.1605", "0.0573", "0.6545"],
        ["Regularized logistic", "1.0518", "0.4241", "0.1578", "0.0338", "0.6349"],
        ["XGBoost", "1.0083", "0.4415", "0.1623", "0.0157", "0.6155"],
        ["Causal TCN", "1.0177", "0.4407", "0.1574", "0.0258", "0.6202"],
      ],
      formats: ["left", "right", "right", "right", "right", "right"],
    });
    addCallout(slide, { x: 58, y: 563, w: 1106, h: 80, eyebrow: "READOUT", headline: "XGBoost is best on loss, rank IC, calibration, and Brier score.", body: "", accent: C.violet, fill: C.paleViolet });
    addNotes(slide, "All metrics use the same 258,195 TCN-aligned primary test observations. Empty rank IC for the class prior is expected because its score is constant.", [
      "reports/tables/forecast_metrics.csv",
      "reports/tables/paired_bootstrap_comparisons.csv",
    ]);
  }

  // 17 — appendix limitations and next tests
  {
    const slide = deck.slides.add();
    addHeader(slide, "Appendix | Claims, limits, and next tests", 17, "APPENDIX C", 43);
    const items = [
      { x: 58, y: 165, n: "01", title: "Top-of-book only", body: "No full depth reconstruction or order-level queue identity.", color: C.violet, fill: C.paleViolet },
      { x: 650, y: 165, n: "02", title: "Historical fills", body: "The simulator is explicit but cannot reproduce live exchange priority.", color: C.teal, fill: C.paleTeal },
      { x: 58, y: 374, n: "03", title: "Short sample", body: "Ten BNB days and three transfer days are a research test, not a production certification.", color: C.orange, fill: C.paleOrange },
      { x: 650, y: 374, n: "04", title: "Conditional claims", body: "No live-performance, capacity, or firm-specific inference is asserted.", color: C.red, fill: C.paleRed },
    ];
    items.forEach((item) => {
      addShape(slide, { x: item.x, y: item.y, w: 572, h: 178, fill: item.fill, line: "none", radius: 10, geometry: "roundRect", name: "limit-panel" });
      addText(slide, item.n, { x: item.x + 23, y: item.y + 22, w: 50, h: 25, size: 14, color: item.color, bold: true, name: "limit-number" });
      addText(slide, item.title, { x: item.x + 23, y: item.y + 61, w: 520, h: 38, size: 25, color: C.ink, bold: true, name: "limit-title" });
      addText(slide, item.body, { x: item.x + 23, y: item.y + 108, w: 520, h: 52, size: 17, color: C.muted, name: "limit-body" });
    });
    addText(slide, "The repository is designed to make these boundaries visible, reproducible, and easy to challenge.", { x: 58, y: 594, w: 1120, h: 43, size: 25, color: C.ink, bold: true, name: "limits-close" });
    addNotes(slide, "Use this appendix to distinguish a rigorous capstone from a production trading system. The limitations are deliberate and documented, and each maps to a concrete next experiment.", [
      "docs/LIMITATIONS.md",
      "docs/MODEL_CARD.md",
      "docs/DATA_CARD.md",
    ]);
  }

  for (const [index, slide] of deck.slides.items.entries()) {
    const stem = `slide-${String(index + 1).padStart(2, "0")}`;
    const png = await deck.export({ slide, format: "png", scale: 1.5 });
    await fs.writeFile(path.join(workDir, `${stem}.png`), new Uint8Array(await png.arrayBuffer()));
    const layout = await slide.export({ format: "layout" });
    await fs.writeFile(path.join(workDir, `${stem}.layout.json`), await layout.text());
  }

  const montage = await deck.export({ format: "webp", montage: true, scale: 1 });
  await fs.writeFile(path.join(workDir, "deck-montage.webp"), new Uint8Array(await montage.arrayBuffer()));
  const pptx = await PresentationFile.exportPptx(deck);
  await pptx.save(path.join(scriptDir, "capstone_presentation.pptx"));
  const inspect = await deck.inspect({ kind: "slide,textbox,shape,image,notes,layout", maxChars: 200000 });
  await fs.writeFile(path.join(workDir, "deck-inspect.ndjson"), inspect.ndjson);
  console.log(`Built ${deck.slides.items.length} slides.`);
  console.log(path.join(scriptDir, "capstone_presentation.pptx"));
}

buildDeck().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
