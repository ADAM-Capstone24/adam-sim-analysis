"""Rerun Model-2 at the as-built and intended tool loads and report the fixture reactions.

Runs inside Abaqus (not the repo venv), from the study's results/ folder:
    cd results
    abaqus cae noGUI=../scripts/fixture_reactions.py
Abaqus writes to any .cae it opens, so this works on a copy in results/, never on model/.

Model units are SI (m, Pa, N); reported lengths are converted to mm.
SET-4 is the outer edge (encastre), SET-5 the 380 mm inner square (U3 and rotations fixed).
"""
import math
import shutil

from abaqus import mdb, openMdb  # noqa: F401
from odbAccess import openOdb

MODEL_CAE = "../model/Capstone_Form_Sim.cae"
WORK_CAE = "Capstone_Form_Sim_work.cae"
REPORT_PATH = "fixture_reactions.txt"
PATCH_AREA = math.pi * 0.020**2  # m^2: the tool partition has a 20 mm radius
TOOL_LOADS = {"m2_asbuilt": 3184000.0 * PATCH_AREA, "m2_1kN": 1000.0}  # N
SHEET_MIN, SHEET_MAX, TOL = 0.85, 1.25, 1e-6  # m: outer edge coordinates
OUTER_EDGE_LENGTH = 400.0  # mm
INNER_PERIMETER = 4 * 380.0  # mm


def run_job(model, job_name, force):
    """Set the tool pressure for the given force, solve, and return the odb path."""
    model.loads["Load-2"].setValuesInStep(stepName="Step-1", magnitude=force / PATCH_AREA)
    job = mdb.Job(name=job_name, model=model.name)
    job.submit()
    job.waitForCompletion()
    return job_name + ".odb"


def inner_square_out_of_plane(rf, odb):
    """Total and peak nodal RF3 on the inner clamp square."""
    values = rf.getSubset(region=odb.rootAssembly.nodeSets["SET-5"]).values
    total = 0.0
    peak = 0.0
    for v in values:
        total += v.data[2]
        peak = max(peak, abs(v.data[2]))
    return total, peak


def outer_edge_draw_in(rf, odb):
    """Inward (draw-in) reaction summed per outer edge, plus the peak nodal |RF|."""
    coords = {n.label: n.coordinates for n in odb.rootAssembly.instances["PART-1-1"].nodes}
    values = rf.getSubset(region=odb.rootAssembly.nodeSets["SET-4"]).values
    edge_totals = [0.0, 0.0, 0.0, 0.0]
    peak = 0.0
    for v in values:
        x, y = coords[v.nodeLabel][0], coords[v.nodeLabel][1]
        # Sign: positive = clamp pushes the sheet inward. Draw-in shows as negative.
        if abs(x - SHEET_MIN) < TOL:
            edge_totals[0] += v.data[0]
        if abs(x - SHEET_MAX) < TOL:
            edge_totals[1] -= v.data[0]
        if abs(y - SHEET_MIN) < TOL:
            edge_totals[2] += v.data[1]
        if abs(y - SHEET_MAX) < TOL:
            edge_totals[3] -= v.data[1]
        peak = max(peak, v.magnitude)
    return [-t for t in edge_totals], peak


def report_case(job_name, force, odb_path):
    """Summarize one solved case as report lines."""
    odb = openOdb(odb_path, readOnly=True)
    frame = odb.steps["Step-1"].frames[-1]
    rf = frame.fieldOutputs["RF"]
    u3_max = max(abs(v.data[2]) for v in frame.fieldOutputs["U"].values) * 1000
    rf3_total, rf3_peak = inner_square_out_of_plane(rf, odb)
    draw_in, rf_peak = outer_edge_draw_in(rf, odb)
    odb.close()

    mean_draw_in = sum(draw_in) / 4
    per_edge = ", ".join(f"{d:.0f}" for d in draw_in)
    return [
        f"{job_name}: tool force {force:.0f} N",
        f"  max |U3| = {u3_max:.2f} mm",
        f"  inner square RF3: total {rf3_total:.0f} N, peak nodal {rf3_peak:.1f} N, "
        f"mean {rf3_total / INNER_PERIMETER:.2f} N/mm",
        f"  outer edge draw-in per edge [N]: {per_edge}",
        f"  mean draw-in {mean_draw_in:.0f} N per edge = "
        f"{mean_draw_in / OUTER_EDGE_LENGTH:.1f} N/mm",
        f"  peak nodal |RF| (outer edge, mid-span) = {rf_peak:.1f} N",
    ]


shutil.copyfile(MODEL_CAE, WORK_CAE)
openMdb(pathName=WORK_CAE)
model = mdb.models["Model-2"]
lines = []
for name, tool_force in TOOL_LOADS.items():
    lines += report_case(name, tool_force, run_job(model, name, tool_force))

with open(REPORT_PATH, "w") as report:
    report.write("\n".join(lines) + "\n")
