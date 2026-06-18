# GUI Overview

RanTM has three main areas: the **left panel** for controls, the **centre panel** for matrix display, and the **right panel** for Twiss and dispersion propagation.

---

## Left Panel

![Left panel](assets/screenshot_left.png)

The left panel contains all controls, organised into sections:

### File

Load an ELEGANT `.mpr` matrix print file. The status bar shows the line name and number of elements parsed after loading.

### Element Selection

- **FROM element** — autocomplete entry for the start element
- **TO element** — autocomplete entry for the end element
- **Swap FROM / TO** — reverses the direction instantly
- **Show C vector** — toggles the C vector display in matrix panels
- **Compute Matrix** — computes M(FROM→TO) and populates the segment list

### Export Options

Controls what is written to the export file:

- **Element matrix (per-element R)** — include each element's own R matrix
- **Cumulative matrix M(from→element)** — include M(FROM→i) for each element
- **C vector** — include the C vector with each matrix block
- **Format** — formatted text (`.txt`) or CSV (`.csv`)

### Plot R Elements

Enter one or more R matrix elements (e.g. `R12, R56`) and choose the X axis (index or element name). Click **Plot** to open an interactive Plotly chart in the browser.

---

## Centre Panel

The centre panel has two views toggled by the **view** button in the segment list.

### Full result view

Shows M(FROM→TO) — the total transfer matrix for the selected segment. The panel header shows direction (forward/reverse), element count, and det(R).

### Element view

Shows two matrix panels stacked vertically:

- **Element matrix** — the individual element's own R matrix as read from the file
- **Cumulative M(FROM→element)** — the accumulated transfer matrix from FROM to this element

Click **← Back to full result** to return to the full result view.

### Segment Elements

A scrollable list of all elements between FROM and TO, showing element index, name, and det(R). Use the **Filter** field to narrow by wildcard pattern (e.g. `MQA*`). Click **view** on any row to inspect that element.

---

## Right Panel — Twiss & Dispersion

![Twiss panel](assets/screenshot_twiss.png)

The Twiss & Dispersion panel propagates initial beam parameters through the currently displayed transfer matrix.

Input fields for initial conditions at FROM:

| Parameter | Description |
|-----------|-------------|
| βx, βy | Horizontal and vertical beta functions (m) |
| αx, αy | Horizontal and vertical alpha functions |
| ηx, ηy | Horizontal and vertical dispersion (m) |
| η'x, η'y | Horizontal and vertical dispersion prime (rad) |

Output values update automatically when you click **view** on a segment element. γ is computed from β and α and displayed alongside. A negative γ value is highlighted in red as it is unphysical.
