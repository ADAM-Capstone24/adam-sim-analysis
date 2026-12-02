# 02: Abaqus forming simulation

**Domain:** mechanical
**Tool(s):** Abaqus/CAE (TODO: version)
**Owner:** [@Mthanson1](https://github.com/Mthanson1)
**Status:** in progress

## Goal
TODO: What question does this forming simulation answer, and which requirement does it verify?

## Setup
- Model file: [`model/Capstone_Form_Sim.cae`](model/Capstone_Form_Sim.cae)
- Key parameters / boundary conditions / loads: TODO
- Material: TODO (load properties from `shared/materials/*.csv`, not values typed into the model)
- Mesh / step / solver settings (Standard or Explicit): TODO

## Assumptions
- TODO

## How to reproduce
1. Open `model/Capstone_Form_Sim.cae` in Abaqus/CAE and submit the job.
2. Run the job with `results/` as the work directory, so the `.odb` and other solver files
   stay out of git.
3. Export the report figures to `results/figures/`.

## Results
TODO

## Conclusions
TODO: Pass/fail against the requirement, margin, next steps.
