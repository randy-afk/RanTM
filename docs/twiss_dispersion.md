# Twiss & Dispersion Propagation

## Overview

The Twiss & Dispersion panel propagates initial beam parameters through the transfer matrix of any element or segment. It updates automatically when you click **view** on a segment element.

---

## Twiss Propagation

Twiss parameters are propagated using the Courant-Snyder matrix method. For each plane, the 2×2 submatrix of R is used:

$$\begin{pmatrix} \beta \\ \alpha \\ \gamma \end{pmatrix}_2 = \begin{pmatrix} m_{11}^2 & -2m_{11}m_{12} & m_{12}^2 \\ -m_{11}m_{21} & m_{11}m_{22} + m_{12}m_{21} & -m_{12}m_{22} \\ m_{21}^2 & -2m_{21}m_{22} & m_{22}^2 \end{pmatrix} \begin{pmatrix} \beta \\ \alpha \\ \gamma \end{pmatrix}_1$$

where for the horizontal plane $m_{ij} = R_{ij}$ (i,j = 1,2) and for the vertical plane $m_{ij} = R_{i+2,j+2}$ (i,j = 1,2).

γ is computed from the input β and α as:

$$\gamma = \frac{1 + \alpha^2}{\beta}$$

A negative output γ is highlighted in red — this indicates an unphysical result, usually from an incorrect initial β.

---

## Dispersion Propagation

Dispersion is propagated using a 4×4 block matrix:

$$\begin{pmatrix} \eta_x \\ \eta'_x \\ \eta_y \\ \eta'_y \end{pmatrix}_2 = \begin{pmatrix} R_{11} & R_{12} & 0 & 0 \\ R_{21} & R_{22} & 0 & 0 \\ 0 & 0 & R_{33} & R_{34} \\ 0 & 0 & R_{43} & R_{44} \end{pmatrix} \begin{pmatrix} \eta_x \\ \eta'_x \\ \eta_y \\ \eta'_y \end{pmatrix}_1 + \begin{pmatrix} R_{16} \\ R_{26} \\ R_{36} \\ R_{46} \end{pmatrix}$$

The off-diagonal blocks are zero under the assumption of no cross-plane coupling (no solenoids or skew quadrupoles). The $R_{i6}$ column provides the chromatic kick from the lattice elements.

---

## Auto-Update Behaviour

- **Compute Matrix** — Twiss panel updates with M(FROM→TO)
- **Click view on segment element** — Twiss panel updates with M(FROM→that element)
- **← Back to full result** — Twiss panel restores M(FROM→TO)
- **Propagate button** — re-runs propagation with current input values without changing the matrix

---

## Use Case

This panel is designed for two workflows:

**Forward propagation** — enter known initial conditions at FROM and track how Twiss and dispersion evolve to the detector or target.

**Back-propagation** — select a downstream element as FROM and an upstream element as TO, enter measured beam parameters at the detector, and track backward to identify where anomalies originate.
