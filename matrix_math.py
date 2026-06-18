"""
matrix_math.py — TM
"""

import numpy as np


def _find_element_index(data, name):
    for i, elem in enumerate(data['elements']):
        if elem['name'] == name:
            return i
    return -1


def _get_concat(data, idx):
    if idx < 0:
        return np.eye(6), np.zeros(6)
    elem = data['elements'][idx]
    return elem['concat_matrix']['R'].copy(), elem['concat_matrix']['C'].copy()


def compute_transfer_matrix(data, name_from, name_to):
    """
    Compute M(FROM→TO) using the file's concatenated matrices and the inverse trick.
    Reference is exit of FROM, exit of TO.
    """
    if name_from.upper() == 'START':
        idx_from = -1
    else:
        idx_from = _find_element_index(data, name_from)
        if idx_from < 0:
            raise ValueError(f"Element '{name_from}' not found.")

    idx_to = _find_element_index(data, name_to)
    if idx_to < 0:
        raise ValueError(f"Element '{name_to}' not found.")

    if idx_from == idx_to:
        raise ValueError(f"Start and end elements are the same: '{name_from}'.")

    forward = idx_to > idx_from

    R_from, C_from = _get_concat(data, idx_from - 1)
    R_to,   C_to   = _get_concat(data, idx_to - 1)

    R_from_inv = np.linalg.inv(R_from)
    R_result   = R_to @ R_from_inv
    C_result   = C_to - R_result @ C_from
    det        = float(np.linalg.det(R_result))

    return {
        'name_from': name_from,
        'name_to':   name_to,
        'idx_from':  idx_from,
        'idx_to':    idx_to,
        'forward':   forward,
        'R':         R_result,
        'C':         C_result,
        'det_R':     det,
    }


def compute_segment_matrices(data, name_from, name_to):
    """
    Compute cumulative matrices from name_from toward name_to by chaining
    individual element matrices read directly from the file.

    Forward  (idx_to > idx_from): R_cum = R_n @ ... @ R_1
    Backward (idx_to < idx_from): each element traversed in reverse, use R_e_inv

    Each entry in the returned list has:
        'name'   : element name
        'index'  : index in data['elements']
        'elem_R' : this element's own matrix (from file)
        'elem_C' : this element's own C vector (from file)
        'R'      : cumulative M(FROM -> exit of this element)
        'C'      : cumulative C vector
        'det_R'  : det of cumulative R
    """
    if name_from.upper() == 'START':
        idx_from = -1
    else:
        idx_from = _find_element_index(data, name_from)
        if idx_from < 0:
            raise ValueError(f"Element '{name_from}' not found.")

    idx_to = _find_element_index(data, name_to)
    if idx_to < 0:
        raise ValueError(f"Element '{name_to}' not found.")

    if idx_from == idx_to:
        raise ValueError(f"Start and end elements are the same.")

    forward = idx_to > idx_from

    if forward:
        indices = range(idx_from, idx_to + 1)
    else:
        indices = range(idx_from, idx_to - 1, -1)

    # Running cumulative starts at identity — chain element matrices in traversal order
    R_cum = np.eye(6)
    C_cum = np.zeros(6)

    results = []
    for i in indices:
        elem  = data['elements'][i]
        R_e   = elem['element_matrix']['R'].copy()
        C_e   = elem['element_matrix']['C'].copy()

        R_cum = R_e @ R_cum
        C_cum = C_e + R_e @ C_cum

        det = float(np.linalg.det(R_cum))
        results.append({
            'name':   elem['name'],
            'index':  i,
            'elem_R': R_e,
            'elem_C': C_e,
            'R':      R_cum.copy(),
            'C':      C_cum.copy(),
            'det_R':  det,
        })

    return results


if __name__ == '__main__':
    import sys
    from parser import parse_mpr

    filepath = sys.argv[1] if len(sys.argv) > 1 else 'MOLLER2027.mpr'
    data = parse_mpr(filepath)
    names = [e['name'] for e in data['elements']]

    print("=== Test 1: forward × reverse = identity ===")
    A, B = names[20], names[60]
    fwd = compute_transfer_matrix(data, A, B)
    rev = compute_transfer_matrix(data, B, A)
    diff = np.max(np.abs(fwd['R'] @ rev['R'] - np.eye(6)))
    print(f"  max |fwd @ rev - I| = {diff:.2e}  (expect ~0)")

    print("\n=== Test 2: segment forward — last entry cumulative matches compute_transfer_matrix ===")
    seg = compute_segment_matrices(data, names[10], names[50])
    tm  = compute_transfer_matrix(data, names[10], names[50])
    diff = np.max(np.abs(seg[-1]['R'] - tm['R']))
    print(f"  max |seg_last - TM| = {diff:.2e}  (expect ~0)")

    print("\n=== Test 3: segment reverse — last entry cumulative ===")
    seg_r = compute_segment_matrices(data, names[50], names[10])
    tm_r  = compute_transfer_matrix(data, names[50], names[10])
    diff = np.max(np.abs(seg_r[-1]['R'] - tm_r['R']))
    print(f"  max |seg_last - TM| = {diff:.2e}  (expect ~0)")

    print("\n=== Test 4: first drift element in segment ===")
    seg2 = compute_segment_matrices(data, names[50], names[53])
    e0 = data['elements'][50]['element_matrix']['R']
    diff = np.max(np.abs(seg2[0]['R'] - e0))
    print(f"  seg[0] vs element matrix: {diff:.2e}  (expect ~0)")


def propagate_twiss(R, beta_x0, alpha_x0, beta_y0, alpha_y0):
    """
    Propagate Twiss parameters through transfer matrix R using
    the Courant-Snyder matrix method.

    Returns dict with beta_x, alpha_x, gamma_x, beta_y, alpha_y, gamma_y.
    """
    result = {}
    for prefix, r0, b0, a0 in [
        ('x', 0, beta_x0, alpha_x0),
        ('y', 2, beta_y0, alpha_y0),
    ]:
        g0 = (1 + a0**2) / b0 if abs(b0) > 1e-30 else 0.0
        M  = R[r0:r0+2, r0:r0+2]
        m11, m12, m21, m22 = M[0,0], M[0,1], M[1,0], M[1,1]
        T = np.array([
            [ m11**2,              -2*m11*m12,       m12**2  ],
            [-m11*m21,  m11*m22 + m12*m21,          -m12*m22 ],
            [ m21**2,              -2*m21*m22,       m22**2  ],
        ])
        b1, a1, g1 = T @ np.array([b0, a0, g0])
        result[f'beta_{prefix}']  = b1
        result[f'alpha_{prefix}'] = a1
        result[f'gamma_{prefix}'] = g1
    return result


def propagate_dispersion(R, eta_x0, etap_x0, eta_y0, etap_y0):
    """
    Propagate dispersion through transfer matrix R using 4×4 block matrix.

    Returns dict with eta_x, etap_x, eta_y, etap_y.
    """
    D = np.zeros((4, 4))
    D[0:2, 0:2] = R[0:2, 0:2]
    D[2:4, 2:4] = R[2:4, 2:4]
    kick = np.array([R[0,5], R[1,5], R[2,5], R[3,5]])
    eta0 = np.array([eta_x0, etap_x0, eta_y0, etap_y0])
    eta1 = D @ eta0 + kick
    return {
        'eta_x':  eta1[0],
        'etap_x': eta1[1],
        'eta_y':  eta1[2],
        'etap_y': eta1[3],
    }
