"""
exporter.py — TM
Writes point-to-point segment matrices to formatted text or CSV.

Options:
  include_element_matrix : bool  — include the individual element R matrix
  include_concat_matrix  : bool  — include the M(from→i) cumulative matrix
  include_c_vector       : bool  — include the C vector with each matrix
  fmt                    : 'text' or 'csv'
"""

import csv
import io
import numpy as np


# ── Text helpers ──────────────────────────────────────────────────────────────

def _fmt_val(v, width=22, decimals=15):
    """Format a float for the text table."""
    s = f"{v:+.{decimals}e}"
    return s.rjust(width)


def _matrix_block_text(name, R, C, include_c):
    """Return a formatted text block for one matrix."""
    lines = []
    lines.append(f"{name}")
    if include_c:
        c_str = "  ".join(_fmt_val(v) for v in C)
        lines.append(f"C:  {c_str}")
    for i, row in enumerate(R, start=1):
        r_str = "  ".join(_fmt_val(v) for v in row)
        lines.append(f"R{i}: {r_str}")
    return lines


def _separator(char="-", width=100):
    return char * width


# ── Main export function ──────────────────────────────────────────────────────

def export_segment(
    filepath,
    segment_results,
    name_from,
    name_to,
    mpr_data,
    include_element_matrix=True,
    include_concat_matrix=True,
    include_c_vector=True,
    fmt='text',
):
    """
    Write segment matrices to filepath.

    segment_results : list of dicts from matrix_math.compute_segment_matrices()
                      Each dict has 'name', 'index', 'R', 'C', 'det_R'.
    mpr_data        : parsed data dict from parser.parse_mpr() — used to
                      look up the original element matrices for the segment.
    """
    if fmt == 'csv':
        _export_csv(filepath, segment_results, name_from, name_to,
                    mpr_data, include_element_matrix, include_concat_matrix,
                    include_c_vector)
    else:
        _export_text(filepath, segment_results, name_from, name_to,
                     mpr_data, include_element_matrix, include_concat_matrix,
                     include_c_vector)


def _export_text(filepath, segment_results, name_from, name_to,
                 mpr_data, include_element_matrix, include_concat_matrix,
                 include_c_vector):
    """Write a clean formatted text file."""
    lines = []
    lines.append(_separator("="))
    lines.append(f"  TM — Transfer Matrix Export")
    lines.append(f"  Line    : {mpr_data.get('line_name', 'unknown')}")
    lines.append(f"  From    : {name_from}")
    lines.append(f"  To      : {name_to}")
    lines.append(f"  Elements: {len(segment_results)}")
    lines.append(_separator("="))
    lines.append("")

    for entry in segment_results:
        elem_name = entry['name']
        idx       = entry['index']
        R_concat  = entry['R']
        C_concat  = entry['C']
        det       = entry['det_R']

        lines.append(_separator("-"))
        lines.append(f"  Element: {elem_name}  (index {idx})  det(R) = {det:+.10f}")
        lines.append(_separator("-"))

        if include_element_matrix:
            # Get the raw element matrix from the parsed data
            elem_R = mpr_data['elements'][idx]['element_matrix']['R']
            elem_C = mpr_data['elements'][idx]['element_matrix']['C']
            lines.append("")
            lines.append("  [Element matrix — this element only]")
            block = _matrix_block_text(elem_name, elem_R, elem_C, include_c_vector)
            for bl in block:
                lines.append("  " + bl)

        if include_concat_matrix:
            lines.append("")
            lines.append(f"  [Cumulative matrix from {name_from} → {elem_name}]")
            block = _matrix_block_text(elem_name, R_concat, C_concat, include_c_vector)
            for bl in block:
                lines.append("  " + bl)

        lines.append("")

    # Final total matrix (last entry's concat = full segment matrix)
    if segment_results:
        last = segment_results[-1]
        lines.append(_separator("="))
        lines.append(f"  Total matrix: {name_from} → {name_to}")
        lines.append(_separator("="))
        block = _matrix_block_text(
            f"{name_from}→{name_to}",
            last['R'], last['C'], include_c_vector
        )
        for bl in block:
            lines.append("  " + bl)
        lines.append("")

    with open(filepath, 'w') as f:
        f.write("\n".join(lines))


def _export_csv(filepath, segment_results, name_from, name_to,
                mpr_data, include_element_matrix, include_concat_matrix,
                include_c_vector):
    """Write a CSV suitable for spreadsheet use."""

    # Build header
    r_headers = [f"R{i+1}{j+1}" for i in range(6) for j in range(6)]
    c_headers = [f"C{i+1}" for i in range(6)]

    rows = []

    for entry in segment_results:
        elem_name = entry['name']
        idx       = entry['index']
        R_concat  = entry['R']
        C_concat  = entry['C']
        det       = entry['det_R']

        if include_element_matrix:
            elem_R = mpr_data['elements'][idx]['element_matrix']['R']
            elem_C = mpr_data['elements'][idx]['element_matrix']['C']
            row = {
                'element':    elem_name,
                'index':      idx,
                'matrix_type': 'element',
                'det_R':      f"{det:.10f}",
            }
            for i in range(6):
                for j in range(6):
                    row[f"R{i+1}{j+1}"] = f"{elem_R[i,j]:.15e}"
            if include_c_vector:
                for i in range(6):
                    row[f"C{i+1}"] = f"{elem_C[i]:.15e}"
            rows.append(row)

        if include_concat_matrix:
            row = {
                'element':    elem_name,
                'index':      idx,
                'matrix_type': f'cumulative_from_{name_from}',
                'det_R':      f"{det:.10f}",
            }
            for i in range(6):
                for j in range(6):
                    row[f"R{i+1}{j+1}"] = f"{R_concat[i,j]:.15e}"
            if include_c_vector:
                for i in range(6):
                    row[f"C{i+1}"] = f"{C_concat[i]:.15e}"
            rows.append(row)

    if not rows:
        return

    fieldnames = ['element', 'index', 'matrix_type', 'det_R'] + r_headers
    if include_c_vector:
        fieldnames += c_headers

    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def format_matrix_display(R, C, include_c=True, precision=6):
    """
    Return a formatted string for display in the GUI matrix panel.
    Uses shorter precision than the export format.
    """
    lines = []

    if include_c:
        c_str = "  ".join(f"{v:+.{precision}e}" for v in C)
        lines.append(f"C:  {c_str}")
        lines.append("")

    # Column header
    col_w = precision + 9
    header = "     " + "".join(f"{'j='+str(j+1):>{col_w}}" for j in range(6))
    lines.append(header)
    lines.append("     " + "-" * (col_w * 6))

    for i, row in enumerate(R):
        row_str = "".join(f"{v:+{col_w}.{precision}e}" for v in row)
        lines.append(f"R{i+1}:  {row_str}")

    return "\n".join(lines)
