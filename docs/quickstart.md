# Getting Started

## Installation

```bash
git clone git@github.com:randy-afk/RanTM.git
cd RanTM
pip install -r requirements.txt
python main.py
```

## Requirements

- Python 3.10+
- PySide6 ≥ 6.5.0
- numpy ≥ 1.24.0
- plotly ≥ 5.0.0

!!! note "conda-forge users"
    If you are using conda-forge PySide6, install with:
    ```bash
    conda install -c conda-forge pyside6 numpy plotly
    ```

---

## Your First Computation

### 1. Load a file

Click **Load .mpr file…** and select your ELEGANT matrix print file. RanTM reads all element matrices and concatenated matrices from the file. The status bar shows the line name and number of elements parsed.

### 2. Select elements

Type in the **FROM** and **TO** fields. As you type, the autocomplete dropdown filters element names from the loaded file. You can type any partial name — for example `MQA` will show all elements containing those letters.

### 3. Compute

Click **Compute Matrix**. RanTM computes M(FROM→TO) and displays:

- The 6×6 R matrix and C vector in the main panel
- The direction (forward or reverse) and number of elements
- det(R) as a symplecticity check (should be +1.000000000)
- The full segment element list with per-element det(R)

### 4. Explore the segment

Scroll through the **Segment Elements** list. Click **view** on any element to see its individual element matrix and cumulative M(FROM→element) side by side.

Use the **Filter** field above the list to narrow by name pattern — for example `MQA*` shows only MQA-type quadrupoles.

### 5. Propagate Twiss

Enter initial Twiss and dispersion parameters in the **Twiss & Dispersion Propagation** panel on the right. Click **Propagate** to see the propagated values. The panel auto-updates whenever you click **view** on a segment element.

### 6. Export

Set your export options and click **Export…** to write matrices to a formatted text file or CSV.
