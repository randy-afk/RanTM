# Physics Reference

## Coordinate System

RanTM uses the standard 6D phase space coordinate vector:

$$\mathbf{x} = (x,\ x',\ y,\ y',\ t,\ \delta)$$

| Coordinate | Description | Unit |
|------------|-------------|------|
| x | Horizontal displacement | m |
| x' | Horizontal angle | rad |
| y | Vertical displacement | m |
| y' | Vertical angle | rad |
| t | Time of flight deviation | s |
| δ | Fractional momentum deviation | — |

---

## Transfer Matrix

The linear transfer map between two points A and B is:

$$\mathbf{x}_B = R \cdot \mathbf{x}_A + C$$

where R is the 6×6 first-order transfer matrix and C is the 6-element centroid vector (closed orbit or chromatic centroid).

For a symplectic system, det(R) = 1 exactly. RanTM displays det(R) for every computed matrix as a symplecticity check.

---

## Point-to-Point Matrix

For a sequence of elements with individual matrices $M_1, M_2, \ldots, M_n$, the cumulative transfer matrix is:

$$M(1 \to n) = M_n \cdot M_{n-1} \cdots M_2 \cdot M_1$$

RanTM computes this by sequential multiplication of the individual element matrices read from the `.mpr` file.

---

## Courant-Snyder Parameters

The Twiss (Courant-Snyder) parameters satisfy:

$$\beta \gamma - \alpha^2 = 1$$

They are propagated using the matrix method:

$$\begin{pmatrix} \beta \\ \alpha \\ \gamma \end{pmatrix}_2 = \mathbf{T} \begin{pmatrix} \beta \\ \alpha \\ \gamma \end{pmatrix}_1$$

where the transport matrix $\mathbf{T}$ is constructed from the 2×2 phase space submatrix $M$ of the transfer matrix:

$$\mathbf{T} = \begin{pmatrix} m_{11}^2 & -2m_{11}m_{12} & m_{12}^2 \\ -m_{11}m_{21} & m_{11}m_{22} + m_{12}m_{21} & -m_{12}m_{22} \\ m_{21}^2 & -2m_{21}m_{22} & m_{22}^2 \end{pmatrix}$$

---

## Dispersion

The dispersion vector $(\eta_x, \eta'_x, \eta_y, \eta'_y)$ propagates as:

$$\boldsymbol{\eta}_2 = \mathbf{D} \cdot \boldsymbol{\eta}_1 + \mathbf{k}$$

where $\mathbf{D}$ is the 4×4 block matrix formed from the diagonal 2×2 submatrices of R, and $\mathbf{k} = (R_{16}, R_{26}, R_{36}, R_{46})^T$ is the chromatic kick vector.

---

## The C Vector

The C vector represents the centroid displacement accumulated through the lattice due to dipole kicks, misalignments, and other closed-orbit perturbations. It is propagated alongside R and is beam-parameter independent — it depends only on the lattice.
