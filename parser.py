"""
parser.py — TM
Parses ELEGANT matrix print (.mpr) files.

File structure:
  Part 1: Element parameter dump (ELEMENTTYPE ELEMENTNAME at z=...m, ...)
  Part 2: Matrix section — repeating blocks of:
      ELEMENTNAME
      C:   c1 c2 c3 c4 c5 c6
      R1:  r11 r12 r13 r14 r15 r16
      ...
      R6:  ...
      Concatenated matrix after last element
      C:   ...
      R1:  ...
      ...
      R6:  ...
  Final block: "full matrix" with C + R1-R6
"""

import re
import numpy as np


def _parse_vector(line):
    """Parse a C: or R#: line into a numpy array of 6 floats."""
    # Strip the label (C:, R1:, R2:, etc.) and parse remaining floats
    parts = line.split(':', 1)
    if len(parts) < 2:
        raise ValueError(f"Cannot parse vector line: {line!r}")
    return np.array([float(x) for x in parts[1].split()])


def _parse_matrix_block(lines, idx):
    """
    Parse a C vector + 6 R rows starting at lines[idx].
    Returns (C, R, next_idx) where C is shape (6,) and R is shape (6,6).
    """
    C = None
    R_rows = []

    while idx < len(lines):
        line = lines[idx].strip()

        if line.startswith('C:'):
            C = _parse_vector(line)
            idx += 1
        elif re.match(r'^R[1-6]:', line):
            R_rows.append(_parse_vector(line))
            idx += 1
            if len(R_rows) == 6:
                break
        else:
            # Unexpected line — stop
            break

    if C is None or len(R_rows) != 6:
        raise ValueError(
            f"Incomplete matrix block at line {idx}: "
            f"got C={'yes' if C is not None else 'no'}, {len(R_rows)} R rows"
        )

    R = np.array(R_rows)  # shape (6,6)
    return C, R, idx


def parse_mpr(filepath):
    """
    Parse an ELEGANT .mpr file.

    Returns a dict:
    {
        'line_name':  str,
        'n_elements': int,
        'elements': [
            {
                'name':           str,
                'element_matrix': {'C': ndarray(6,), 'R': ndarray(6,6)},
                'concat_matrix':  {'C': ndarray(6,), 'R': ndarray(6,6)},
            },
            ...
        ],
        'full_matrix': {'C': ndarray(6,), 'R': ndarray(6,6)},
    }
    """

    with open(filepath, 'r') as f:
        raw_lines = f.readlines()

    lines = [l.rstrip('\n') for l in raw_lines]
    n = len(lines)

    # ── Extract header info ───────────────────────────────────────────────────
    line_name = None
    n_elements = None

    for line in lines[:10]:
        m = re.match(r'^line name:\s*(\S+)', line.strip())
        if m:
            line_name = m.group(1)
        m2 = re.match(r'^line has\s+(\d+)\s+elements', line.strip())
        if m2:
            n_elements = int(m2.group(1))

    # ── Find where the matrix section starts ─────────────────────────────────
    # The matrix section begins after the element parameter dump.
    # It starts with a bare element name line (no 'at z=' suffix),
    # followed immediately by 'C:' on the next non-empty line.
    matrix_start = None
    for i in range(len(lines)):
        line = lines[i].strip()
        if not line:
            continue
        # Must be a bare word (element name) — no spaces, no '=', no 'at z='
        if re.match(r'^[A-Za-z]\w*$', line) and 'at' not in line:
            # Check that the next non-empty line starts with 'C:'
            for j in range(i + 1, min(i + 4, len(lines))):
                nxt = lines[j].strip()
                if not nxt:
                    continue
                if nxt.startswith('C:'):
                    matrix_start = i
                break
        if matrix_start is not None:
            break

    if matrix_start is None:
        raise ValueError("Could not find the matrix section in the file.")

    # ── Parse matrix blocks ───────────────────────────────────────────────────
    elements = []
    full_matrix = None
    idx = matrix_start

    while idx < n:
        line = lines[idx].strip()

        if not line:
            idx += 1
            continue

        # "full matrix" sentinel — the final total line matrix
        if line.lower() == 'full matrix':
            idx += 1
            # Skip blank lines
            while idx < n and not lines[idx].strip():
                idx += 1
            C, R, idx = _parse_matrix_block(lines, idx)
            full_matrix = {'C': C, 'R': R}
            continue

        # "Concatenated matrix after last element" — skip this label line
        if line.lower().startswith('concatenated matrix'):
            idx += 1
            continue

        # Bare element name
        if re.match(r'^[A-Za-z]\w*$', line):
            elem_name = line
            idx += 1

            # Skip blank lines
            while idx < n and not lines[idx].strip():
                idx += 1

            # Parse element matrix (C + R1-R6)
            C_elem, R_elem, idx = _parse_matrix_block(lines, idx)

            # Skip blank lines
            while idx < n and not lines[idx].strip():
                idx += 1

            # Expect "Concatenated matrix after last element"
            if idx < n and lines[idx].strip().lower().startswith('concatenated matrix'):
                idx += 1

            # Skip blank lines
            while idx < n and not lines[idx].strip():
                idx += 1

            # Parse concatenated matrix
            C_cat, R_cat, idx = _parse_matrix_block(lines, idx)

            elements.append({
                'name':           elem_name,
                'element_matrix': {'C': C_elem, 'R': R_elem},
                'concat_matrix':  {'C': C_cat,  'R': R_cat},
            })
            continue

        # Anything else (parameter lines from part 1 leaking in, etc.) — skip
        idx += 1

    return {
        'line_name':  line_name,
        'n_elements': n_elements,
        'elements':   elements,
        'full_matrix': full_matrix,
    }


# ── Quick self-test ───────────────────────────────────────────────────────────
if __name__ == '__main__':
    import sys

    filepath = sys.argv[1] if len(sys.argv) > 1 else 'MOLLER2027.mpr'
    print(f"Parsing: {filepath}")
    data = parse_mpr(filepath)

    print(f"Line name : {data['line_name']}")
    print(f"n_elements (header) : {data['n_elements']}")
    print(f"Elements parsed     : {len(data['elements'])}")

    # Show first element
    e0 = data['elements'][0]
    print(f"\nFirst element: {e0['name']}")
    print(f"  Element C : {e0['element_matrix']['C']}")
    print(f"  Element R :\n{e0['element_matrix']['R']}")
    print(f"  Concat  C : {e0['concat_matrix']['C']}")
    print(f"  Concat  R :\n{e0['concat_matrix']['R']}")

    # Show last element
    eN = data['elements'][-1]
    print(f"\nLast element: {eN['name']}")
    print(f"  Concat  C : {eN['concat_matrix']['C']}")
    print(f"  Concat  R :\n{eN['concat_matrix']['R']}")

    # Show full matrix
    if data['full_matrix']:
        print(f"\nFull matrix C : {data['full_matrix']['C']}")
        print(f"Full matrix R :\n{data['full_matrix']['R']}")

        # Sanity check: full matrix R should match last element concat R
        diff = np.max(np.abs(data['full_matrix']['R'] - eN['concat_matrix']['R']))
        print(f"\nSanity check — max |full_R - last_concat_R| = {diff:.2e}")
        print("  (should be ~0 if parser is correct)")
