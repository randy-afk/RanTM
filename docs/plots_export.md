# Plots & Export

## R Matrix Element Plot

The **Plot R Elements** panel plots any combination of R matrix elements along the segment as a function of element position.

### Usage

1. Enter one or more element names in the text field, separated by commas — for example `R12, R34, R56`
2. As you type, autocomplete suggests valid R matrix elements (R11 through R66)
3. Choose the X axis: **Index** (integer position in segment) or **Element name**
4. Click **Plot** — an interactive Plotly chart opens in your browser

### Notes

- Multiple elements appear as separate colour-coded traces
- Element names are disambiguated if duplicates exist in the lattice (e.g. `D2812#1`, `D2812#2`)
- The plot uses the Ran\* dark teal-green colour palette
- Pan, zoom, and hover are available in the browser

---

## Export

The **Export Options** panel writes the segment matrices to a file.

### Options

| Option | Description |
|--------|-------------|
| Element matrix (per-element R) | Each element's own R matrix from the file |
| Cumulative matrix M(from→element) | M(FROM→i) for each element in the segment |
| C vector | Include the C vector with each matrix block |
| Formatted text (.txt) | Clean human-readable output |
| CSV / spreadsheet (.csv) | One row per element per matrix type, all 36 R elements as separate columns |

### Text format example

```
====================================================================================================
  TM — Transfer Matrix Export
  Line    : HALLA
  From    : D2800
  To      : DUMPFC
  Elements: 316
====================================================================================================

----------------------------------------------------------------------------------------------------
  Element: ITV2C00  (index 1)  det(R) = +1.0000000000
----------------------------------------------------------------------------------------------------

  [Element matrix — this element only]
  ITV2C00
  C:   +0.000000e+00  ...
  R1:  +1.000000e+00  ...
  ...

  [Cumulative matrix from D2800 → ITV2C00]
  ...
```

### CSV format

The CSV file has one row per element per matrix type. Columns are:

`element, index, matrix_type, det_R, R11, R12, ..., R66, C1, C2, ..., C6`

This format is suitable for loading into spreadsheets or Python for further analysis.

!!! tip "Export button"
    The Export button is only enabled after a segment has been computed. The default filename includes the FROM and TO element names.
