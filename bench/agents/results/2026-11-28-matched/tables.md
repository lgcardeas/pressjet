# Full-session results

Arithmetic means per assigned export. Tokens are CLI-reported. All PDFs were rescored with Poppler.

## Four general tasks

| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | baseline | 12/12 | 111/111 | 114,023 | 11,735 | 2,340 | 116,363 | 20.2 | 0.0806 |
| Claude Code | pressjet | 11/12 | 110/111 | 145,706 | 14,901 | 2,202 | 147,908 | 19.0 | 0.0947 |
| Codex | baseline | 12/12 | 111/111 | 214,821 | 18,042 | 2,441 | 217,261 | 57.3 | — |
| Codex | pressjet | 12/12 | 111/111 | 158,904 | 18,701 | 1,288 | 160,192 | 35.1 | — |

| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |
| --- | --- | ---: | ---: | ---: |
| Claude Code | input | -27.8% | -57.1% to -5.0% | 5/12 |
| Claude Code | freshInput | -27.0% | -32.3% to -21.8% | 0/12 |
| Claude Code | cachedInput | -27.9% | -60.3% to -3.2% | 5/12 |
| Claude Code | output | +5.9% | -11.1% to +20.8% | 9/12 |
| Claude Code | totalTokens | -27.1% | -56.1% to -4.4% | 5/12 |
| Claude Code | seconds | +6.4% | -7.5% to +18.7% | 9/12 |
| Claude Code | usd | -17.5% | -29.5% to -6.4% | 2/12 |
| Codex | input | +26.0% | +19.2% to +31.8% | 10/12 |
| Codex | freshInput | -3.7% | -20.6% to +10.8% | 2/12 |
| Codex | cachedInput | +28.8% | +21.9% to +34.6% | 11/12 |
| Codex | output | +47.2% | +44.4% to +50.1% | 12/12 |
| Codex | totalTokens | +26.3% | +19.5% to +32.0% | 10/12 |
| Codex | seconds | +38.7% | +36.1% to +41.2% | 12/12 |

## dispatch-1

| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | baseline | 3/3 | 21/21 | 91,218 | 7,600 | 850 | 92,068 | 11.3 | 0.0472 |
| Claude Code | pressjet | 3/3 | 21/21 | 83,900 | 11,007 | 723 | 84,623 | 9.3 | 0.0585 |
| Codex | baseline | 3/3 | 21/21 | 97,092 | 8,516 | 837 | 97,929 | 26.4 | — |
| Codex | pressjet | 3/3 | 21/21 | 96,461 | 20,173 | 392 | 96,852 | 15.6 | — |

| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |
| --- | --- | ---: | ---: | ---: |
| Claude Code | input | +8.0% | +8.0% to +8.0% | 3/3 |
| Claude Code | freshInput | -44.8% | -45.4% to -44.3% | 0/3 |
| Claude Code | cachedInput | +12.8% | +12.8% to +12.8% | 3/3 |
| Claude Code | output | +14.9% | +4.5% to +25.3% | 3/3 |
| Claude Code | totalTokens | +8.1% | +8.0% to +8.2% | 3/3 |
| Claude Code | seconds | +18.2% | +16.1% to +21.9% | 3/3 |
| Claude Code | usd | -23.9% | -26.7% to -21.1% | 0/3 |
| Codex | input | +0.7% | -4.6% to +11.3% | 1/3 |
| Codex | freshInput | -136.9% | -194.2% to -80.1% | 0/3 |
| Codex | cachedInput | +13.9% | +2.4% to +26.2% | 3/3 |
| Codex | output | +53.2% | +35.3% to +61.3% | 3/3 |
| Codex | totalTokens | +1.1% | -4.0% to +11.4% | 1/3 |
| Codex | seconds | +40.9% | +27.2% to +48.8% | 3/3 |

## dispatch-200

| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | baseline | 3/3 | 21/21 | 92,287 | 7,985 | 906 | 93,193 | 11.5 | 0.0494 |
| Claude Code | pressjet | 3/3 | 21/21 | 84,424 | 11,298 | 725 | 85,148 | 8.7 | 0.0597 |
| Codex | baseline | 3/3 | 21/21 | 126,810 | 12,719 | 875 | 127,685 | 27.9 | — |
| Codex | pressjet | 3/3 | 21/21 | 126,107 | 9,755 | 652 | 126,759 | 23.7 | — |

| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |
| --- | --- | ---: | ---: | ---: |
| Claude Code | input | +8.5% | +8.3% to +9.0% | 3/3 |
| Claude Code | freshInput | -41.5% | -43.3% to -38.1% | 0/3 |
| Claude Code | cachedInput | +13.3% | +13.1% to +13.5% | 3/3 |
| Claude Code | output | +20.0% | +11.3% to +32.2% | 3/3 |
| Claude Code | totalTokens | +8.6% | +8.3% to +9.2% | 3/3 |
| Claude Code | seconds | +24.1% | +21.2% to +28.9% | 3/3 |
| Claude Code | usd | -20.9% | -23.7% to -16.7% | 0/3 |
| Codex | input | +0.6% | -70.1% to +45.5% | 2/3 |
| Codex | freshInput | +23.3% | +9.3% to +32.7% | 3/3 |
| Codex | cachedInput | -2.0% | -79.9% to +46.7% | 2/3 |
| Codex | output | +25.4% | -7.8% to +60.4% | 2/3 |
| Codex | totalTokens | +0.7% | -69.6% to +45.6% | 2/3 |
| Codex | seconds | +15.1% | -17.7% to +41.9% | 2/3 |

## invoice

| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | baseline | 3/3 | 30/30 | 98,168 | 11,253 | 2,693 | 100,861 | 21.1 | 0.0806 |
| Claude Code | pressjet | 3/3 | 30/30 | 182,033 | 15,103 | 2,671 | 184,704 | 22.4 | 0.1038 |
| Codex | baseline | 3/3 | 30/30 | 291,749 | 29,562 | 3,414 | 295,163 | 74.5 | — |
| Codex | pressjet | 3/3 | 30/30 | 168,727 | 26,690 | 1,307 | 170,034 | 34.5 | — |

| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |
| --- | --- | ---: | ---: | ---: |
| Claude Code | input | -85.4% | -147.7% to -39.8% | 0/3 |
| Claude Code | freshInput | -34.2% | -42.6% to -25.9% | 0/3 |
| Claude Code | cachedInput | -92.1% | -161.5% to -41.6% | 0/3 |
| Claude Code | output | +0.8% | -15.1% to +15.5% | 2/3 |
| Claude Code | totalTokens | -83.1% | -143.9% to -38.3% | 0/3 |
| Claude Code | seconds | -5.8% | -27.9% to +9.2% | 2/3 |
| Claude Code | usd | -28.7% | -45.3% to -13.7% | 0/3 |
| Codex | input | +42.2% | +31.9% to +47.3% | 3/3 |
| Codex | freshInput | +9.7% | -35.7% to +33.7% | 1/3 |
| Codex | cachedInput | +45.8% | +37.1% to +51.2% | 3/3 |
| Codex | output | +61.7% | +60.5% to +62.6% | 3/3 |
| Codex | totalTokens | +42.4% | +32.3% to +47.4% | 3/3 |
| Codex | seconds | +53.6% | +52.5% to +54.5% | 3/3 |

## report

| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | baseline | 3/3 | 30/30 | 139,474 | 11,971 | 2,689 | 142,163 | 24.6 | 0.0875 |
| Claude Code | pressjet | 2/3 | 29/30 | 195,894 | 15,919 | 3,054 | 198,948 | 26.2 | 0.1122 |
| Codex | baseline | 3/3 | 30/30 | 162,678 | 12,960 | 2,330 | 165,008 | 55.4 | — |
| Codex | pressjet | 3/3 | 30/30 | 174,121 | 16,254 | 1,610 | 175,730 | 39.8 | — |

| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |
| --- | --- | ---: | ---: | ---: |
| Claude Code | input | -40.5% | -153.5% to +14.4% | 1/3 |
| Claude Code | freshInput | -33.0% | -54.0% to -14.6% | 0/3 |
| Claude Code | cachedInput | -41.2% | -165.8% to +16.5% | 1/3 |
| Claude Code | output | -13.6% | -100.0% to +35.0% | 1/3 |
| Claude Code | totalTokens | -39.9% | -152.5% to +14.8% | 1/3 |
| Claude Code | seconds | -6.6% | -60.6% to +29.1% | 1/3 |
| Claude Code | usd | -28.2% | -80.0% to +8.1% | 1/3 |
| Codex | input | -7.0% | -45.3% to +21.7% | 1/3 |
| Codex | freshInput | -25.4% | -48.8% to -3.0% | 0/3 |
| Codex | cachedInput | -5.4% | -45.0% to +23.7% | 2/3 |
| Codex | output | +30.9% | +24.4% to +36.1% | 3/3 |
| Codex | totalTokens | -6.5% | -44.3% to +21.8% | 1/3 |
| Codex | seconds | +28.2% | +20.1% to +35.2% | 3/3 |

## datasheet

| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | baseline | 3/3 | 18/18 | 107,461 | 11,297 | 1,805 | 109,265 | 16.8 | 0.0728 |
| Claude Code | pressjet | 3/3 | 18/18 | 95,694 | 13,172 | 1,217 | 96,912 | 11.5 | 0.0731 |
| Codex | baseline | 3/3 | 18/18 | 195,563 | 15,254 | 1,953 | 197,516 | 47.9 | — |
| Codex | pressjet | 3/3 | 18/18 | 145,741 | 16,077 | 1,067 | 146,808 | 32.6 | — |

| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |
| --- | --- | ---: | ---: | ---: |
| Claude Code | input | +10.9% | -12.3% to +28.7% | 2/3 |
| Claude Code | freshInput | -16.6% | -19.4% to -14.7% | 0/3 |
| Claude Code | cachedInput | +14.2% | -11.4% to +33.1% | 2/3 |
| Claude Code | output | +32.5% | +25.6% to +43.5% | 3/3 |
| Claude Code | totalTokens | +11.3% | -11.6% to +28.9% | 2/3 |
| Claude Code | seconds | +31.3% | +24.7% to +40.4% | 3/3 |
| Claude Code | usd | -0.4% | -6.2% to +6.9% | 1/3 |
| Codex | input | +25.5% | +22.4% to +26.9% | 3/3 |
| Codex | freshInput | -5.4% | -21.2% to +11.2% | 1/3 |
| Codex | cachedInput | +28.1% | +24.5% to +31.2% | 3/3 |
| Codex | output | +45.4% | +33.0% to +58.1% | 3/3 |
| Codex | totalTokens | +25.7% | +22.6% to +27.0% | 3/3 |
| Codex | seconds | +32.1% | +25.3% to +41.1% | 3/3 |

## contract

| Agent | Condition | Verified PDFs | Checks passed | Total input | Fresh input | Output | Total tokens | Seconds | USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Code | baseline | 3/3 | 33/33 | 110,989 | 12,419 | 2,175 | 113,164 | 18.5 | 0.0813 |
| Claude Code | pressjet | 3/3 | 33/33 | 109,201 | 15,411 | 1,868 | 111,069 | 15.7 | 0.0897 |
| Codex | baseline | 3/3 | 33/33 | 209,293 | 14,392 | 2,066 | 211,359 | 51.5 | — |
| Codex | pressjet | 3/3 | 33/33 | 147,028 | 15,785 | 1,168 | 148,195 | 33.7 | — |

| Agent | Metric | Savings | Descriptive 95% interval | Pairs with lower usage |
| --- | --- | ---: | ---: | ---: |
| Claude Code | input | +1.6% | -48.0% to +21.8% | 2/3 |
| Claude Code | freshInput | -24.1% | -33.4% to -16.5% | 0/3 |
| Claude Code | cachedInput | +4.8% | -50.5% to +25.5% | 2/3 |
| Claude Code | output | +14.1% | +0.6% to +20.0% | 3/3 |
| Claude Code | totalTokens | +1.9% | -46.9% to +21.7% | 2/3 |
| Claude Code | seconds | +15.0% | +1.9% to +23.7% | 3/3 |
| Claude Code | usd | -10.4% | -26.3% to -0.5% | 0/3 |
| Codex | input | +29.8% | +27.1% to +31.1% | 3/3 |
| Codex | freshInput | -9.7% | -15.0% to -2.6% | 0/3 |
| Codex | cachedInput | +32.7% | +29.4% to +34.2% | 3/3 |
| Codex | output | +43.5% | +40.1% to +48.3% | 3/3 |
| Codex | totalTokens | +29.9% | +27.2% to +31.3% | 3/3 |
| Codex | seconds | +34.5% | +28.8% to +40.1% | 3/3 |

## PDF producers across all tasks

| Agent | Condition | Producer metadata | PDFs |
| --- | --- | --- | ---: |
| Claude Code | baseline | ReportLab PDF Library - (opensource) | 16 |
| Claude Code | baseline | WeasyPrint 70.0 | 2 |
| Claude Code | pressjet | Pressjet 0.1.0 | 18 |
| Codex | baseline | ReportLab PDF Library - (opensource) | 18 |
| Codex | pressjet | Pressjet 0.1.0 | 18 |

The [per-run CSV](runs.csv) includes paths to the underlying PDFs and traces. The [summaries](summary.csv) also give resources consumed per verified PDF, with failed attempts charged to their assigned condition.
