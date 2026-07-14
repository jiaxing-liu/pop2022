# Mathematica analysis

## Scope and source versions

The repository contains 15 notebook paths but only four distinct SHA-256
contents. All input cells of the four unique notebooks were read as Wolfram
Notebook expressions; cached graphics were treated only as visual evidence.
Mathematica is not installed in the current environment, which is an expected
constraint rather than a failure.

| Case | Canonical unique notebook | Active expansion |
|---|---|---|
| symmetric, (Z_X=0.06) | `up-down-symm-Rx0.95-Zx0.06/script/4terms-symm.nb` | (psi_p+c_1\psi_1+\cdots+c_4\psi_4) |
| symmetric, (Z_X=0.08) | `up-down-symm-Rx0.95-Zx0.08/script/4terms-symm.nb` | same four-term basis |
| asymmetric | `up-down-asymm-reply-ZhipengChen/script/UpDownAsymme7terms.nb` | (psi_p+c_1\psi_1+\cdots+c_7\psi_7) |
| non-unit triangularity | `6terms-triangularity-not-1/script/triangularity6terms.nb` | (psi_p+c_1\psi_1+\cdots+c_4\psi_4+c_5\psi_8+c_6\psi_9) in notebook-local numbering |

All duplicate paths and hashes are listed in `docs/SOURCE_INVENTORY.md` and
`reference/source_manifest.csv`.

## Equation and particular solution

The notebook operator is the paper's normalized Grad-Shafranov operator

\[
\Delta^*\psi
=R\frac{\partial}{\partial R}\left(\frac{1}{R}
\frac{\partial\psi}{\partial R}\right)
+\frac{\partial^2\psi}{\partial Z^2}
=\psi_{RR}-\frac{1}{R}\psi_R+\psi_{ZZ}.
\]

The active particular solution in every notebook is

\[
\psi_p(R,Z)=\frac{a}{8}R^4
+\frac{b}{2}\left(R^2\ln R-\frac{R^2}{2}\right).
\]

It obeys

\[
\Delta^*\psi_p=aR^2+b,
\qquad
J_\phi=-aR-\frac{b}{R},
\]

because the paper uses (Delta^*\psi=-R J_\phi). This independently confirms
(dp/d\psi=-a) and (F,dF/d\psi=-b), not the unsigned illustrative profile
relations in the task text. See discrepancy D-001.

Its derivatives are

\[
\psi_{p,R}=\frac{a}{2}R^3+bR\ln R,
\quad \psi_{p,Z}=0,
\quad \psi_{p,RR}=\frac{3a}{2}R^2+b(\ln R+1),
\quad \psi_{p,RZ}=\psi_{p,ZZ}=0.
\]

## Homogeneous basis and numbering

The authoritative ordering below follows the paper. The triangularity notebook
renames paper (psi_8,psi_9) to local `psi5`, `psi6`; the new Python API will
retain the paper numbering and a separate ordered-basis list.

| Paper index | Expression | Symmetric four-term | Asymmetric seven-term | Triangularity six-term |
|---:|---|:---:|:---:|:---:|
| 1 | (1) | yes | yes | yes |
| 2 | (R^2) | yes | yes | yes |
| 3 | (Z^2-R^2\ln R) | yes | yes | yes |
| 4 | (R^4-4R^2Z^2) | yes | yes | yes |
| 5 | (Z) | no | yes | no |
| 6 | (R^2Z) | no | yes | no |
| 7 | (Z^3-3R^2Z\ln R) | no | yes | no |
| 8 | (2Z^4-9R^2Z^2-12R^2Z^2\ln R+3R^4\ln R) | no | no | yes, local `psi5` |
| 9 | (R^6-12R^4Z^2+8R^2Z^4) | no | no | yes, local `psi6` |

Direct symbolic application of (Delta^*) gives zero for every row. In
particular, the leading term of (psi_8) is (2Z^4). A grid-400 MATLAB copy and
a late pasted notebook cell contain stale (2Z^2) text; neither is active or
mathematically homogeneous (D-003).

## First derivatives

Let (L=\ln R). The active expressions differentiate to:

| Basis | (partial_R\psi_i) | (partial_Z\psi_i) |
|---:|---|---|
| 1 | (0) | (0) |
| 2 | (2R) | (0) |
| 3 | (-R(2L+1)) | (2Z) |
| 4 | (4R^3-8RZ^2) | (-8R^2Z) |
| 5 | (0) | (1) |
| 6 | (2RZ) | (R^2) |
| 7 | (-3RZ(2L+1)) | (3Z^2-3R^2L) |
| 8 | (-30RZ^2-24RZ^2L+12R^3L+3R^3) | (8Z^3-18R^2Z-24R^2ZL) |
| 9 | (6R^5-48R^3Z^2+16RZ^4) | (-24R^4Z+32R^2Z^3) |

## Second derivatives

| Basis | (partial_{RR}\psi_i) | (partial_{RZ}\psi_i) | (partial_{ZZ}\psi_i) |
|---:|---|---|---|
| 1 | (0) | (0) | (0) |
| 2 | (2) | (0) | (0) |
| 3 | (-(2L+3)) | (0) | (2) |
| 4 | (12R^2-8Z^2) | (-16RZ) | (-8R^2) |
| 5 | (0) | (0) | (0) |
| 6 | (2Z) | (2R) | (0) |
| 7 | (-3Z(2L+3)) | (-3R(2L+1)) | (6Z) |
| 8 | (21R^2+36R^2L-54Z^2-24Z^2L) | (-60RZ-48RZL) | (24Z^2-18R^2-24R^2L) |
| 9 | (30R^4-144R^2Z^2+16Z^4) | (-96R^3Z+64RZ^3) | (-24R^4+96R^2Z^2) |

The triangularity notebook stores a manually copied (psi_{8,ZZ}) beginning
with `4` rather than (24Z^2). Its active coefficient solve uses Mathematica's
`D`-generated first derivatives, so this defect did not affect the saved case;
the copied second derivative must not be reused (D-004).

## Linear-system construction

For an ordered basis vector (h=(\psi_{i_1},\ldots,\psi_{i_n})) and linear
constraint functionals ({\cal L}_k), Mathematica constructs

\[
A_{kj}={\cal L}_k[\psi_{i_j}],\qquad
d_k=t_k-{\cal L}_k[\psi_p],\qquad Ac=d.
\]

The target (t_k) is zero in the active notebooks because each case fixes an
additive flux gauge explicitly. The Python implementation will build and emit
this matrix rather than embedding the evaluated decimal equations.

### Up-down symmetric cases

Unknown order: ((c_1,c_2,c_3,c_4)).

Active row order:

1. (psi_R(R_X,Z_X)=0);
2. (psi_Z(R_X,Z_X)=0);
3. (psi(R_a,0)=0);
4. (psi_R(R_a,0)=0).

Even parity makes (psi_Z(R_a,0)=0) automatic and mirrors the upper X point to
the lower one. Rows 3 and 4 define the axis gauge and radial stationarity. The
computed matrix ranks are four; 2-norm condition numbers are approximately
`8.60e2` for (Z_X=0.06) and `5.53e2` for (Z_X=0.08).

### Up-down asymmetric case

Unknown order: ((c_1,c_2,c_3,c_4,c_5,c_6,c_7)).

Active row order:

1. (psi_R(0.95,-0.06)=0);
2. (psi_Z(0.95,-0.06)=0);
3. (psi(1,0)=0);
4. (psi_R(1,0)=0);
5. (psi_Z(1,0)=0);
6. (psi_R(0.94,0.07)=0);
7. (psi_Z(0.94,0.07)=0).

The matrix is rank seven with 2-norm condition number about `1.01e3`. The two
stationary X points are not constrained to equal flux. Their evaluated fluxes
are (9.154913521292052\times10^{-5}) (lower) and
(1.562951154459591\times10^{-4}) (upper); the lower value defines the stored
LCFS. This is a material interpretation recorded as D-007.

### Non-unit triangularity case

Unknown order in the notebook:
((c_1,c_2,c_3,c_4,c_5,c_6)), where local (c_5,c_6) multiply paper
(psi_8,psi_9).

Active row order:

1. (psi_R(0.98,0.06)=0);
2. (psi_Z(0.98,0.06)=0);
3. (psi(0.98,0.06)=0);
4. (psi_R(1,0)=0);
5. (psi(1.05,0)=0);
6. (psi(0.95,0)=0).

Thus the X point and both prescribed midplane boundary points share one flux;
the notebook chooses that flux as zero. It does not set the axis flux to zero.
The matrix is full rank but has 2-norm condition number about `3.88e7`, explaining
the last-digit sensitivity among pasted coefficient sets. The Fortran constant
`Rx=0.95` is a stale/unused value: its coefficients and the paper use
(R_X=0.98), while (0.95) is the inner midplane point.

## Parameters, solutions, and gauge conversion

All notebooks substitute machine-real case parameters before calling `Solve`;
they do not use exact rational arithmetic or arbitrary precision in the active
cells. The values below are therefore reference decimals, not exact constants.

| Case | (a,b) | Geometry | Active notebook coefficients | (psi_X) in axis-zero gauge |
|---|---|---|---|---:|
| symmetric 0.06 | (1.2,-1) | axis ((1,0)), X ((0.95,\pm0.06)) | `(0.019709223637670623, -0.271002113528763, -0.5368326674931565, -0.14870711010890764)` | `1.028179315517852e-4` |
| symmetric 0.08 | (1.2,-1) | axis ((1,0)), X ((0.95,\pm0.08)) | `(-0.018131522088763535, -0.28016850535069426, -0.36713690094355733, -0.10169997256054222)` | `1.3260096980750868e-4` |
| asymmetric | (1.2,-1) | axis ((1,0)), lower X ((0.95,-0.06)), upper saddle ((0.94,0.07)) | `(0.003573468452954459, -0.27185498567558064, -0.47058390246065673, -0.13171848277737383, -0.021558794216718625, 0.021558794216712016, 0.01798785500182487)` | `9.154913521292052e-5` at lower X |
| triangularity, notebook gauge | (1.2,-1) | axis (R=1), X ((0.98,\pm0.06)), (R_i=0.95,R_o=1.05) | `(-6.119612156767404, -48.34792010962021, 67.41154981545255, 49.380510246584436, -20.712085573063746, 4.686934294591067)` | boundary is zero; axis is about `-8.77252121e-5` |
| triangularity, Fortran/MATLAB axis gauge | same | same | `(-6.119524431273406, -48.347920106906166, 67.41154981193068, 49.3805102439085, -20.71208557183913, 4.686934294271061)` | `8.772521209721162e-5` |

Only the constant basis coefficient should change under an exact gauge shift.
The additional (10^{-9})-scale differences in the triangularity table are
consistent with its ill-conditioned machine-precision solve. Regression tests
will compare constraint and flux residuals as well as raw coefficients.

## Meaning of (psi(R_a,Z_a)=0)

Setting the axis flux to zero in the four-term and seven-term notebooks is purely
an additive gauge choice: (Delta^*), magnetic fields, contours at corresponding
shifted levels, and matched currents are unchanged by adding a constant. The
triangularity notebook demonstrates the alternative boundary-zero gauge. The new
solver will expose the gauge in metadata and default reference cases to the
axis-zero convention used by the Fortran matching files.

## Precomputed and inactive material

- Each notebook contains evaluated coefficients, replacement rules, and cached
  plots. These are regression evidence, not an alternate algorithm.
- The asymmetric notebook has a malformed `Clear` list containing a Chinese comma.
  Active assignments overwrite the affected symbols, so the saved result remains
  interpretable.
- A hand-expanded, inactive asymmetric upper-(psi_Z) equation swaps factors;
  the active `Solve` calls the correctly differentiated function.
- The asymmetric notebook contains pasted alternative coefficient sets, including
  sign-reversed odd-parity coefficients. They are not connected to the active
  parameter/solve cell and will not be treated as golden outputs.
- The triangularity notebook contains late pasted expressions with (2Z^2), old
  coefficients, and the faulty manual second derivative described above. The
  active initial definition, paper, primary MATLAB script, and Fortran agree on
  (2Z^4).

## Verification requirements carried into Python

1. SymPy expressions must make all nine homogeneous operator residuals exactly
   zero and the particular residual exactly (aR^2+b).
2. Symbolic first/second derivatives must agree with an independently hand-coded
   NumPy implementation at random (R>0,Z) points.
3. Both implementations must construct matrices independently and reproduce the
   case constraints, ranks, condition numbers, coefficients, gauges, and X-point
   fluxes above.
4. The triangularity test must explicitly reject the stale (2Z^2) expression.
5. No cached notebook plot or pasted decimal equation may be used to generate the
   production matrix.
