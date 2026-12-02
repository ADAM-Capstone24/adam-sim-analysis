# 02: Abaqus forming simulation

**Domain:** mechanical
**Tool(s):** Abaqus/CAE Learning Edition 2026
**Owner:** [@Mthanson1](https://github.com/Mthanson1)
**Status:** in progress

## Goal
Find the reaction forces a 1 kN forming tool load induces at the sheet fixture, to justify
how much clamping (number and rating of toggle clamps) the fixture frame needs.
The tool pushes the sheet out of plane, and the sheet draws in from the clamped edges.

`Model-2` (Job-3) is the fixture case: the tool is at the centre of the sheet, the outer edge is clamped, and an
inner clamp line holds the sheet down. `Model-1` and `Model-1-Copy` are earlier iterations.

## Setup
Model file: [`model/Capstone_Form_Sim.cae`](model/Capstone_Form_Sim.cae).

**Units: the model is in SI (m, Pa, N, kg/m³), not the repo's mm/MPa.**

It holds three models, each with one job. They share the sheet, material, step and load magnitude:

- **Sheet:** a flat 400 × 400 mm square in the XY plane (x, y from 0.85 to 1.25 m, z = 0).
  The tool contact is a circular partition with a 20 mm radius (1256.6 mm² area).
- **Material:** `Material-1`, linear elastic, E = 70 GPa, ν = 0.33, ρ = 2700 kg/m³ (aluminium).
  It has no plasticity.
- **Section:** homogeneous shell, t = 1 mm, 5 Simpson integration points.
- **Mesh:** S4 shells with some S3, global seed 20 mm.
- **Load:** uniform pressure of 3.184 MPa on the contact circle (`Surf-1`).
  The tool is modelled as pressure only: there's no tool part and no contact.
- **Step:** Static, General, 1 s, ramped load, initial and max increment 1, up to 100 increments.

| Model | Job | Load patch | Edge BCs | NLGEOM | Mesh |
|-------|-----|------------|----------|--------|------|
| `Model-1` | Job-1 | Centre, (1.05, 1.05) m | BC-1: two outer edges encastre. BC-2: the other two outer edges U3 = UR1 = UR2 = 0 (free to slide in-plane). | Off | 573 nodes, 542 elements, 4 on the patch |
| `Model-1-Copy` | Job-2 | Off-centre, (0.90, 1.20) m, 20 mm from the inner clamp line | BC-1: all four outer edges encastre. BC-2: a 380 × 380 mm inner square (10 mm inset) U3 = UR1 = UR2 = UR3 = 0. | On | 663 nodes, 632 elements, 30 on the patch |
| `Model-2` | Job-3 | Centre, (1.05, 1.05) m | Same as `Model-1-Copy` | On | 833 nodes, 805 elements, 32 on the patch |

> **The saved load is 4 kN, not 1 kN.** 3.184 MPa × 1256.6 mm² = 4.0 kN. 3.184 MPa gives 1 kN
> over a circle with a 20 mm *diameter*, so the partition was probably drawn with the diameter
> typed as the radius. [`scripts/fixture_reactions.py`](scripts/fixture_reactions.py) reruns
> `Model-2` at both loads; the 1 kN case uses 0.796 MPa on the existing patch.
> The saved `.cae` still holds 3.184 MPa.

> **Sheet size:** the model is 400 × 400 mm; the design review slide says 450 × 450 mm.
> TODO: confirm which one is the workpiece.

## Assumptions
- The tool load is a uniform pressure on a fixed circular patch, with no contact, friction or tool stiffness.
- Linear elastic material. Stresses past yield are not physical, so plastic forming can't be predicted.
- The clamps are idealised as continuous lines: the outer edge is fully fixed, and the inner square
  is fixed out of plane but free to slide in-plane. Real toggle clamps are discrete and hold the
  sheet in-plane only by friction.
- A single static tool position at the centre of the sheet. Other tool positions along the toolpath aren't checked.

## How to reproduce
Abaqus writes to any `.cae` it opens, even without saving, so work from a copy, never from `model/`.

1. `cd results`
2. `abaqus cae noGUI=../scripts/fixture_reactions.py`
   (with the Learning Edition: `"C:\Program Files\SIMULIA\CAE\2026LE\win_b64\code\bin\SMALauncherLE.exe" cae noGUI=../scripts/fixture_reactions.py`)
3. The script copies the model into `results/`, solves `Model-2` at 4 kN and at 1 kN, and writes
   `results/fixture_reactions.txt`. Solver files stay in `results/`, which git ignores.

The Learning Edition caps models at 1000 nodes, so `Model-2` (833 nodes) has little room left
for mesh refinement.

## Results
`Model-2`, static at the end of the step, from `results/fixture_reactions.txt`:

| | As saved (4.0 kN) | Intended (1.0 kN) |
|---|---|---|
| Max out-of-plane deflection U3 | 11.4 mm | 7.0 mm |
| **Out-of-plane hold-down** (inner square, RF3): total | 3910 N | 976 N |
| per length (mean) | 2.57 N/mm | 0.64 N/mm |
| peak nodal (20 mm node spacing) | 103 N | 26 N |
| **In-plane draw-in** (outer edge): per edge | 20.7 kN | 7.8 kN |
| per length (mean) | 51.7 N/mm | 19.6 N/mm |
| peak nodal \|RF\|, at mid-edge | 1718 N | 650 N |

The as-saved run reproduces the design review figure exactly: the 1.718 kN peak RF magnitude from Job-3.

Three things the slide's contour plot doesn't show:
- **The 1.718 kN peak is in-plane draw-in, not out-of-plane force.** RF3 on the outer edge is zero.
  The inner clamp square carries all of the out-of-plane load.
- **The response is nonlinear (NLGEOM).** At 1 kN the draw-in is 38% of the 4 kN value, not 25%,
  because the sheet carries the load as a membrane in tension.
- **Peak nodal values depend on the mesh.** They scale with node spacing (20 mm here), so size the
  clamps from the N/mm figures.

## Conclusions
Draft, for the intended 1 kN tool load:
- Out-of-plane hold-down is small: about 1 kN in total, 0.64 N/mm on average around the clamp line.
- The real clamping demand is in-plane draw-in: about 20 N/mm on average and about 32 N/mm at mid-edge
  (650 N over a 20 mm node spacing), about 7.8 kN per edge. Toggle clamps resist this only by
  friction, so the clamp force needed per unit length is roughly draw-in / (2μ), with friction on both faces of the sheet.
- TODO: choose μ for the clamp pads, set clamp spacing and rating, and add margin.
- TODO: resolve the 400 vs 450 mm sheet size. Consider a plastic material (for example AA3003-O
  from `shared/materials/`) and off-centre tool positions, which load one edge harder.
