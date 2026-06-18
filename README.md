# RanTM — Transfer Matrix Viewer

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![PySide6](https://img.shields.io/badge/UI-PySide6-teal.svg)](https://doc.qt.io/qtforpython/)

RanTM is a standalone GUI tool for reading, computing, and visualising transfer matrices from ELEGANT matrix print (`.mpr`) files. It is part of the [Ran\* suite](https://github.com/randy-afk/) of accelerator physics tools.

![RanTM Screenshot](docs/assets/screenshot_main.png)

---

## Features

- Load any ELEGANT `.mpr` matrix print file
- Compute M(A→B) between any two elements — forward or reverse
- Individual element matrix + cumulative M(FROM→element) view
- Wildcard filter for segment element list
- R matrix element plots along the segment (Plotly, opens in browser)
- Twiss and dispersion propagation (βx, αx, γx, βy, αy, γy, ηx, η'x, ηy, η'y)
- Export to formatted text or CSV

---

## Installation

```bash
git clone git@github.com:randy-afk/RanTM.git
cd RanTM
pip install -r requirements.txt
python main.py
```

---

## Requirements

- Python 3.10+
- PySide6 ≥ 6.5.0
- numpy ≥ 1.24.0
- plotly ≥ 5.0.0

---

## Usage

1. Click **Load .mpr file…** and select your ELEGANT matrix print file
2. Type element names in the **FROM** and **TO** fields — autocomplete filters as you type
3. Click **Compute Matrix** to compute M(FROM→TO)
4. Browse the **Segment Elements** list — click **view** on any element to see its individual and cumulative matrices
5. Use the **Twiss & Dispersion** panel on the right to propagate initial beam parameters
6. Use **Plot R Elements** to plot any R matrix element along the segment
7. Use **Export** to write matrices to text or CSV

---

## License

MIT — Copyright (c) 2026 Randika Gamage
