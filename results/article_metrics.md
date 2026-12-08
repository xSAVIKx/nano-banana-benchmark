# Nano Banana Benchmark — Measured Results

- **Generated:** `2026-12-08T18:23:04.934778+00:00`
- **Nano Banana 2.1 Thinking Level:** `medium`

## Model Performance & Cost Summary (Oldest → Newest)

| Model | Model ID | Released | Passed | Avg Latency | Median Latency | Avg Cost / Image | Total Run Cost |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **Nano Banana (Original)** | `gemini-2.5-flash-image` | 2025-08-26 | 11/11 | 7.62s | 6.92s | \$0.0388 | \$0.4269 |
| **Nano Banana Pro** | `gemini-3-pro-image` | 2025-11-20 | 11/11 | 15.51s | 13.18s | \$0.1692 | \$1.8617 |
| **Nano Banana 2** | `gemini-3.1-flash-image` | 2026-02-26 | 11/11 | 11.15s | 9.14s | \$0.1033 | \$1.1363 |
| **Nano Banana 2 Lite** | `gemini-3.1-flash-lite-image` | 2026-06-30 | 10/11 | 3.29s | 2.94s | \$0.0458 | \$0.4578 |
| **Nano Banana 2.1** | `gemini-nano-banana-2.1` | 2026-10-06 | 11/11 | 18.55s | 14.89s | \$0.0593 | \$0.6522 |
| **Nano Banana 3** | `gemini-nano-banana-3` | 2026-12-08 | 11/11 | 15.36s | 13.03s | \$0.0488 | \$0.5363 |

## Per-Prompt Breakdown

### Rainy Tokyo Ramen Alley (`photo_street_market`)
- **Category:** Photorealism & Prompt Adherence | **Aspect Ratio:** `16:9` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 1344×768 (1K) | 5.51s | 108 / 1290 | \$0.0387 | `images/photo_street_market/nb1_original.png` |
| Nano Banana Pro | OK | 1376×768 (1K) | 12.10s | 108 / 1306 | \$0.1569 | `images/photo_street_market/nb_pro.png` |
| Nano Banana 2 | OK | 1376×768 (1K) | 8.88s | 108 / 1618 | \$0.0972 | `images/photo_street_market/nb2.png` |
| Nano Banana 2 Lite | OK | 1376×768 (1K) | 3.13s | 108 / 1592 | \$0.0478 | `images/photo_street_market/nb2_lite.png` |
| Nano Banana 2.1 | OK | 1376×768 (1K) | 14.59s | 108 / 1571 | \$0.0473 | `images/photo_street_market/nb2_1.png` |
| Nano Banana 3 | OK | 1344×756 (1K) | 9.99s | 108 / 1120 | \$0.0367 | `images/photo_street_market/nb3.png` |

### Macro Studio Product Shot (`photo_macro_watch`)
- **Category:** Photorealism & Prompt Adherence | **Aspect Ratio:** `1:1` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 1024×1024 (1K) | 5.29s | 88 / 1290 | \$0.0387 | `images/photo_macro_watch/nb1_original.png` |
| Nano Banana Pro | OK | 1024×1024 (1K) | 11.59s | 88 / 1269 | \$0.1525 | `images/photo_macro_watch/nb_pro.png` |
| Nano Banana 2 | OK | 1024×1024 (1K) | 9.14s | 88 / 1600 | \$0.0961 | `images/photo_macro_watch/nb2.png` |
| Nano Banana 2 Lite | OK | 1024×1024 (1K) | 2.83s | 88 / 1590 | \$0.0477 | `images/photo_macro_watch/nb2_lite.png` |
| Nano Banana 2.1 | OK | 1024×1024 (1K) | 12.06s | 88 / 1571 | \$0.0473 | `images/photo_macro_watch/nb2_1.png` |
| Nano Banana 3 | OK | 1024×1024 (1K) | 25.79s | 88 / 1120 | \$0.0418 | `images/photo_macro_watch/nb3.png` |

### Chalkboard Coffee Menu (`text_coffee_menu`)
- **Category:** Text Rendering & Infographics | **Aspect Ratio:** `3:4` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 864×1184 (1K) | 5.27s | 134 / 1290 | \$0.0387 | `images/text_coffee_menu/nb1_original.png` |
| Nano Banana Pro | OK | 896×1200 (1K) | 12.35s | 134 / 1350 | \$0.1623 | `images/text_coffee_menu/nb_pro.png` |
| Nano Banana 2 | OK | 896×1200 (1K) | 8.33s | 134 / 1523 | \$0.0916 | `images/text_coffee_menu/nb2.png` |
| Nano Banana 2 Lite | OK | 896×1200 (1K) | 2.31s | 134 / 1361 | \$0.0409 | `images/text_coffee_menu/nb2_lite.png` |
| Nano Banana 2.1 | OK | 896×1200 (1K) | 15.37s | 134 / 1569 | \$0.0473 | `images/text_coffee_menu/nb2_1.png` |
| Nano Banana 3 | OK | 864×1152 (1K) | 7.78s | 134 / 1120 | \$0.0369 | `images/text_coffee_menu/nb3.png` |

### 4-Step Solar Energy Infographic (`infographic_solar`)
- **Category:** Text Rendering & Infographics | **Aspect Ratio:** `16:9` | **Target Size:** `2K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 1344×768 (1K) | 6.92s | 122 / 1290 | \$0.0387 | `images/infographic_solar/nb1_original.png` |
| Nano Banana Pro | OK | 2752×1536 (2K) | 24.41s | 122 / 1797 | \$0.2159 | `images/infographic_solar/nb_pro.png` |
| Nano Banana 2 | OK | 2752×1536 (2K) | 14.06s | 122 / 2028 | \$0.1219 | `images/infographic_solar/nb2.png` |
| Nano Banana 2 Lite | OK | 1376×768 (1K) | 2.56s | 122 / 1564 | \$0.0470 | `images/infographic_solar/nb2_lite.png` |
| Nano Banana 2.1 | OK | 2752×1536 (2K) | 29.71s | 122 / 2735 | \$0.0822 | `images/infographic_solar/nb2_1.png` |
| Nano Banana 3 | OK | 2720×1530 (2K) | 13.83s | 122 / 1680 | \$0.0553 | `images/infographic_solar/nb3.png` |

### Character Anchor (Turn 1) (`char_turn1_base`)
- **Category:** Multi-Reference & Editing | **Aspect Ratio:** `3:4` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 864×1184 (1K) | 6.11s | 81 / 1290 | \$0.0387 | `images/char_turn1_base/nb1_original.png` |
| Nano Banana Pro | OK | 896×1200 (1K) | 11.57s | 81 / 1270 | \$0.1526 | `images/char_turn1_base/nb_pro.png` |
| Nano Banana 2 | OK | 896×1200 (1K) | 8.30s | 81 / 1600 | \$0.0961 | `images/char_turn1_base/nb2.png` |
| Nano Banana 2 Lite | OK | 896×1200 (1K) | 2.56s | 81 / 1591 | \$0.0478 | `images/char_turn1_base/nb2_lite.png` |
| Nano Banana 2.1 | OK | 896×1200 (1K) | 12.91s | 81 / 1456 | \$0.0438 | `images/char_turn1_base/nb2_1.png` |
| Nano Banana 3 | OK | 864×1152 (1K) | 9.55s | 81 / 1120 | \$0.0362 | `images/char_turn1_base/nb3.png` |

### Conversational Scene Edit (Turn 2) (`char_turn2_edit`)
- **Category:** Multi-Reference & Editing | **Aspect Ratio:** `3:4` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 864×1184 (1K) | 9.57s | 338 / 1290 | \$0.0388 | `images/char_turn2_edit/nb1_original.png` |
| Nano Banana Pro | OK | 896×1200 (1K) | 13.18s | 338 / 1264 | \$0.1524 | `images/char_turn2_edit/nb_pro.png` |
| Nano Banana 2 | OK | 896×1200 (1K) | 8.16s | 338 / 1270 | \$0.0767 | `images/char_turn2_edit/nb2.png` |
| Nano Banana 2 Lite | OK | 896×1200 (1K) | 3.91s | 1200 / 1427 | \$0.0431 | `images/char_turn2_edit/nb2_lite.png` |
| Nano Banana 2.1 | OK | 896×1200 (1K) | 13.95s | 1200 / 1432 | \$0.0448 | `images/char_turn2_edit/nb2_1.png` |
| Nano Banana 3 | OK | 864×1152 (1K) | 10.93s | 1200 / 1120 | \$0.0381 | `images/char_turn2_edit/nb3.png` |

### Twilight Campfire + Hat Edit (Turn 3) (`char_turn3_edit`)
- **Category:** Multi-Reference & Editing | **Aspect Ratio:** `3:4` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 864×1184 (1K) | 10.77s | 362 / 1290 | \$0.0388 | `images/char_turn3_edit/nb1_original.png` |
| Nano Banana Pro | OK | 896×1200 (1K) | 12.51s | 362 / 1273 | \$0.1535 | `images/char_turn3_edit/nb_pro.png` |
| Nano Banana 2 | OK | 896×1200 (1K) | 7.72s | 362 / 1287 | \$0.0778 | `images/char_turn3_edit/nb2.png` |
| Nano Banana 2 Lite | OK | 896×1200 (1K) | 4.84s | 1224 / 1464 | \$0.0442 | `images/char_turn3_edit/nb2_lite.png` |
| Nano Banana 2.1 | OK | 896×1200 (1K) | 13.27s | 1224 / 1438 | \$0.0450 | `images/char_turn3_edit/nb2_1.png` |
| Nano Banana 3 | OK | 864×1152 (1K) | 27.52s | 1224 / 1120 | \$0.0437 | `images/char_turn3_edit/nb3.png` |

### Starry Night Wide Pull-Back (Turn 4) (`char_turn4_edit`)
- **Category:** Multi-Reference & Editing | **Aspect Ratio:** `3:4` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 864×1184 (1K) | 10.11s | 357 / 1290 | \$0.0388 | `images/char_turn4_edit/nb1_original.png` |
| Nano Banana Pro | OK | 896×1200 (1K) | 13.84s | 357 / 1270 | \$0.1531 | `images/char_turn4_edit/nb_pro.png` |
| Nano Banana 2 | OK | 896×1200 (1K) | 9.33s | 357 / 1464 | \$0.0884 | `images/char_turn4_edit/nb2.png` |
| Nano Banana 2 Lite | OK | 896×1200 (1K) | 4.93s | 1219 / 1493 | \$0.0451 | `images/char_turn4_edit/nb2_lite.png` |
| Nano Banana 2.1 | OK | 896×1200 (1K) | 14.89s | 1219 / 1501 | \$0.0469 | `images/char_turn4_edit/nb2_1.png` |
| Nano Banana 3 | OK | 864×1152 (1K) | 11.33s | 1219 / 1120 | \$0.0382 | `images/char_turn4_edit/nb3.png` |

### Multi-Reference Character + Object Fusion (`multi_ref_fusion`)
- **Category:** Multi-Reference & Editing | **Aspect Ratio:** `16:9` | **Target Size:** `1K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 1344×768 (1K) | 9.62s | 608 / 1290 | \$0.0389 | `images/multi_ref_fusion/nb1_original.png` |
| Nano Banana Pro | OK | 1376×768 (1K) | 16.56s | 608 / 1280 | \$0.1548 | `images/multi_ref_fusion/nb_pro.png` |
| Nano Banana 2 | OK | 1376×768 (1K) | 9.72s | 608 / 1420 | \$0.0861 | `images/multi_ref_fusion/nb2.png` |
| Nano Banana 2 Lite | SKIPPED | — | — | — | — | Requires 2 reference images; Nano Banana 2 Lite supports max 1. |
| Nano Banana 2.1 | OK | 1376×768 (1K) | 27.87s | 2332 / 1857 | \$0.0592 | `images/multi_ref_fusion/nb2_1.png` |
| Nano Banana 3 | OK | 1344×756 (1K) | 21.17s | 2332 / 1120 | \$0.0416 | `images/multi_ref_fusion/nb3.png` |

### Ultra-Wide 21:9 Panoramic Landscape (`res_panoramic_21_9`)
- **Category:** Resolution & Aspect Ratios | **Aspect Ratio:** `21:9` | **Target Size:** `2K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 1536×672 (1K) | 8.00s | 74 / 1306 | \$0.0392 | `images/res_panoramic_21_9/nb1_original.png` |
| Nano Banana Pro | OK | 3168×1344 (2K) | 18.18s | 74 / 1249 | \$0.1500 | `images/res_panoramic_21_9/nb_pro.png` |
| Nano Banana 2 | OK | 3168×1344 (2K) | 14.40s | 74 / 2072 | \$0.1244 | `images/res_panoramic_21_9/nb2.png` |
| Nano Banana 2 Lite | OK | 1584×672 (1K) | 2.96s | 74 / 1526 | \$0.0458 | `images/res_panoramic_21_9/nb2_lite.png` |
| Nano Banana 2.1 | OK | 3168×1344 (2K) | 20.58s | 74 / 2095 | \$0.0630 | `images/res_panoramic_21_9/nb2_1.png` |
| Nano Banana 3 | OK | 3061×1312 (2K) | 13.03s | 74 / 1680 | \$0.0525 | `images/res_panoramic_21_9/nb3.png` |

### 4K Fine-Detail Botanical Library (`res_4k_detail`)
- **Category:** Resolution & Aspect Ratios | **Aspect Ratio:** `16:9` | **Target Size:** `4K`

| Model | Status | Resolution | Latency | Tokens (In / Out) | Est. Cost | Image / Note |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Nano Banana (Original) | OK | 1344×768 (1K) | 6.66s | 87 / 1290 | \$0.0387 | `images/res_4k_detail/nb1_original.png` |
| Nano Banana Pro | OK | 5504×3072 (4K) | 24.30s | 87 / 2147 | \$0.2578 | `images/res_4k_detail/nb_pro.png` |
| Nano Banana 2 | OK | 5504×3072 (4K) | 24.57s | 87 / 2998 | \$0.1800 | `images/res_4k_detail/nb2.png` |
| Nano Banana 2 Lite | OK | 1376×768 (1K) | 2.91s | 87 / 1616 | \$0.0485 | `images/res_4k_detail/nb2_lite.png` |
| Nano Banana 2.1 | OK | 5504×3072 (4K) | 28.84s | 87 / 4182 | \$0.1256 | `images/res_4k_detail/nb2_1.png` |
| Nano Banana 3 | OK | 5440×3060 (4K) | 18.07s | 87 / 3780 | \$0.1154 | `images/res_4k_detail/nb3.png` |
