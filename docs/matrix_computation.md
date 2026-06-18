# Matrix Computation

## File Format

RanTM reads ELEGANT matrix print files (`.mpr`) produced by the `&matrix_output` namelist. Each element in the file has two matrix blocks:

- **Element matrix** — the transfer matrix of that element alone
- **Concatenated matrix** — the cumulative product from the start of the line to the exit of that element

Each block contains a 6-element **C vector** and a **6×6 R matrix** in (x, x', y, y', t, δ) phase space.

---

## Point-to-Point Transfer Matrix

To compute M(A→B) between any two elements, RanTM chains the individual element matrices read directly from the file:

**Forward (A upstream of B):**

$$M(A \to B) = M_B \cdot M_{B-1} \cdots M_{A+1} \cdot M_A$$

**Reverse (A downstream of B):**

$$M(A \to B) = M_B \cdot M_{B+1} \cdots M_{A-1} \cdot M_A$$

where each $M_i$ is the individual element matrix for element $i$.

This approach works for any FROM→TO pair regardless of position in the lattice, and does not rely on the concatenated matrices stored in the file.

!!! note "Symplecticity check"
    The det(R) value shown for each matrix should be +1.000000000 for a symplectic transfer matrix. Small deviations indicate floating-point accumulation from chaining many individual matrices.

---

## C Vector Propagation

The C vector (centroid offset) propagates as:

$$C(A \to B) = C_B + R_B \cdot C_{B-1} + \cdots$$

accumulated through the same element chain.

---

## Element View

When you click **view** on a segment element, two matrices are shown:

- **Element matrix** — exactly as read from the `.mpr` file for that element
- **Cumulative M(FROM→element)** — the accumulated product from FROM to this element using the chained individual matrices

---

## Direction

RanTM detects direction automatically from the element indices. The direction label shows **Forward** or **Reverse** and the number of elements in the segment.

!!! warning "Reverse traversal"
    The reverse cumulative matrices are computed by chaining the individual element matrices from the file in reverse order. These will not exactly match a separately run reversed ELEGANT simulation, since ELEGANT computes element matrices natively for the reversed lattice. For exact agreement with a reversed run, load the reversed `.mpr` file directly.
