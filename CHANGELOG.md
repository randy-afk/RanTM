# Changelog

## v1.0.0 — 2026-06-18

Initial release.

### Features

- Load any ELEGANT matrix print (`.mpr`) file
- Parse all element matrices and concatenated matrices
- Autocomplete element name picker for FROM and TO elements
- Compute arbitrary point-to-point transfer matrix M(A→B) in either direction
- Forward and reverse traversal using individual element matrix chaining
- Element view popup showing element matrix and cumulative M(FROM→element)
- Wildcard filter for segment element list (e.g. `MQA*`, `IPM*`)
- R matrix element plot along segment via Plotly (browser output)
- Twiss and dispersion propagation panel (βx, αx, γx, βy, αy, γy, ηx, η'x, ηy, η'y)
- Export segment matrices to formatted text or CSV
- Export options: element matrix, cumulative matrix, C vector
- Dark teal-green theme consistent with Ran\* suite
