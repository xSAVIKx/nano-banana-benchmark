# Nano Banana Image Generation Benchmark

Reproducible benchmark scripts, raw telemetry JSONs, and original output images comparing all six Google Gemini Nano Banana image generation models (December 2026).

Companion write-up and interactive before/after viewer:
https://serhiichuk.dev/blog/benchmarking-google-nano-banana-image-models/

## Models tested (11 prompts, 65/65 eligible calls)

| Model | API model ID | Released | Passed | Avg / median latency | Est. avg / total cost |
| --- | --- | --- | --- | --- | --- |
| Nano Banana (Original) | `gemini-2.5-flash-image` | 2025-08-26 | 11/11 | 7.62s / 6.92s | $0.0388 / $0.4269 |
| Nano Banana Pro | `gemini-3-pro-image` | 2025-11-20 | 11/11 | 15.51s / 13.18s | $0.1692 / $1.8617 |
| Nano Banana 2 | `gemini-3.1-flash-image` | 2026-02-26 | 11/11 | 11.15s / 9.14s | $0.1033 / $1.1363 |
| Nano Banana 2 Lite | `gemini-3.1-flash-lite-image` | 2026-06-30 | 10/11 | 3.29s / 2.94s | $0.0458 / $0.4578 |
| Nano Banana 2.1 | `gemini-nano-banana-2.1` | 2026-10-06 | 11/11 | 18.55s / 14.89s | $0.0593 / $0.6522 |
| Nano Banana 3 | `gemini-nano-banana-3` | 2026-12-08 | 11/11 | 15.36s / 13.03s | $0.0488 / $0.5363 |

Nano Banana 2 Lite was skipped on `multi_ref_fusion` (max 1 reference image).

## Download original full-resolution outputs

The raw PNGs (~306 MB total) are attached to [Release `v1.0.0`](https://github.com/xSAVIKx/nano-banana-benchmark/releases/tag/v1.0.0):

- **`nano-banana-main-65-images.zip`** (222 MB) — all 65 original full-res PNGs across 6 models × 11 prompts, plus `results.json` and the standalone `comparison.html` viewer.
- **`nano-banana-nb3-exclusives.zip`** (50 MB) — Nano Banana 3 exclusive mode outputs: full `10880×6120` (66.6 MP, 43 MB) 8K PNG, native RGBA compass PNG, single-call 3-layer decomposition PNGs, editable `roastery_logo.svg`, and `exclusives_report.json`.
- **`nano-banana-thinking-ablations.zip`** (33 MB) — `thinking_level` (`minimal` and `high`) PNGs and telemetry JSONs for Nano Banana 2.1 and Nano Banana 3.

All telemetry JSON files (`results/results.json`, ablation JSONs, `exclusives_report.json`) and `results/nb3_exclusives/roastery_logo.svg` are committed directly in this repository.

## Re-run the benchmark

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your-api-key"

# Preview the test matrix and estimated cost
python benchmark.py --dry-run

# Run the suite (or a single model)
python benchmark.py --models nb3 --skip-existing

# Test Nano Banana 3 exclusive modes (8K, RGBA, 3-layer decomposition, SVG)
python test_nb3_features.py

# Rebuild the standalone HTML comparison viewer from cached results
python build_report.py
```

## License

MIT — see [LICENSE](LICENSE).
