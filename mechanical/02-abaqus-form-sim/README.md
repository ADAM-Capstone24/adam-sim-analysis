# 02: Abaqus forming simulation

**Domain:** mechanical
**Tool(s):** Abaqus/CAE Learning Edition 2026
**Owner:** [@Mthanson1](https://github.com/Mthanson1)
**Status:** in progress

## Goal
TODO: What question does this study answer, and which requirement does it verify?
The job descriptions in the model read "Tensile Stress Result for 1 kN Applied Forming Load"
(Job-1, Job-2) and "Simulation of Forming Load Applied In Center of Part" (Job-3).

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

All three jobs show *completed* in the .cae, but no `.odb` results files are in the repo.

> **Check the load:** 3.184 MPa × 1256.6 mm² = **4.0 kN**, not the 1 kN in the job descriptions.
> 3.184 MPa gives 1 kN over a circle with a 20 mm *diameter*, so the partition may have been
> drawn with the diameter typed as the radius. Either the radius should be 10 mm or the
> pressure should be 0.796 MPa.

## Assumptions
- The tool load is a uniform pressure on a fixed circular patch, with no contact, friction or tool stiffness.
- Linear elastic material. Stresses past yield are not physical, so plastic forming can't be predicted.
- TODO

## How to reproduce
1. Open `model/Capstone_Form_Sim.cae` in Abaqus/CAE and submit the job.
2. Run the job with `results/` as the work directory, so the `.odb` and other solver files
   stay out of git.
3. Export the report figures to `results/figures/`.

The Learning Edition caps models at 1000 nodes, so `Model-2` (833 nodes) has little room left
for mesh refinement.

## Results
TODO

## Conclusions
TODO: Pass/fail against the requirement, margin, next steps.
