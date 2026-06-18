# RanTM — Transfer Matrix Viewer

RanTM is a standalone GUI tool for reading, computing, and visualising transfer matrices from ELEGANT matrix print (`.mpr`) files. It is part of the Ran\* suite of accelerator physics tools developed at Jefferson Lab.

---

## What RanTM Does

Given an ELEGANT `.mpr` file, RanTM lets you compute the transfer matrix between **any two elements** in the beamline — forward or backward — without rerunning ELEGANT. It chains the individual element matrices read directly from the file, so you are not limited to the cumulative matrices stored in the file.

Key capabilities:

- Compute M(A→B) for any pair of elements in either direction
- View the individual element matrix and cumulative M(FROM→element) for every element in the segment
- Propagate Twiss parameters and dispersion through the computed matrix
- Plot any R matrix element along the segment
- Export matrices to formatted text or CSV

---

## Part of the Ran\* Suite

| Tool | Description |
|------|-------------|
| **RanOptics** | Accelerator optics plotting GUI |
| **RanTM** | Transfer matrix viewer ← you are here |
| **RanDistViewer** | Turn-by-turn bunch distribution viewer |
| **RanOrbit** | Orbit response matrix and correction |
| **RanBucket** | RF bucket and longitudinal dynamics |
| **RanDiagram** | Tune resonance diagram |
| **RanPlot** | General-purpose scientific figure editor |
| **RanMatrix** | 6×6 transfer matrix lattice builder |

---

## Quick Links

- [Getting Started](quickstart.md)
- [GUI Overview](overview.md)
- [Matrix Computation](matrix_computation.md)
- [Twiss & Dispersion](twiss_dispersion.md)
- [Plots & Export](plots_export.md)
- [Physics Reference](physics.md)
