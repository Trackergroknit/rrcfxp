# Presentation

The main deck is designed as a 10–12 minute research defense, followed by three technical appendix slides.

- `capstone_presentation.pdf` is the locally generated PDF export.
- `capstone_presentation.pptx` is the locally generated editable PowerPoint with speaker notes and per-slide sources.

The two rendered presentation files are intentionally excluded from the current public release. The build source remains available so they can be regenerated and published later.
- [`build_deck.mjs`](build_deck.mjs) contains the presentation-native source used to compose the deck.

## Suggested pacing

| Slides | Purpose | Time |
|---|---|---:|
| 1–3 | Research tension and end-to-end question | 1.5 min |
| 4–6 | Causal protocol, label design, and model ladder | 2.5 min |
| 7–10 | Forecast evidence, ablation, transfer, and decay | 3.0 min |
| 11–13 | Taker and passive execution stress tests | 3.0 min |
| 14 | Decision boundary and next research gate | 1.0 min |
| 15–17 | Technical appendix, as needed | Q&A |

The deck deliberately avoids claiming firm endorsement or live profitability. Its central result is the boundary between a measurable predictive effect and an execution-sensitive trading effect.
