# Solver model for the Meridian Logistics night-shift assignment.
# Instance token: FG-AD25714E75
#
# Formulation: binary x[job, line]; solve to minimize total running cost subject
# to the reconciled brief:
#   A  each line runs at most 4 jobs
#   B  clearance eligibility (Section G waives Section F, so J6 is cleared for M1)
#   C  separation pairs
#   D  tier precedence (strictly lower tier number)
#   E2 line M2 runs exactly 3 jobs (equality); Section E is guidance only, not a rule
# Solver: scipy.optimize.milp (HiGHS MILP solver).
import json
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds

INSTANCE = "FG-AD25714E75"
MACHINES = ["M1", "M2", "M3", "M4", "M5", "M6"]
TIER = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5, "M6": 6}
JOBS = [f"J{i}" for i in range(1, 19)]

COST = {
 "J1": {"M1": 8, "M2": 12, "M3": 1, "M4": 13, "M5": 8, "M6": 11},
 "J2": {"M1": 12, "M2": 7, "M3": 12, "M4": 12, "M5": 3, "M6": 13},
 "J3": {"M1": 11, "M2": 12, "M3": 7, "M4": 2, "M5": 7, "M6": 10},
 "J4": {"M1": 1, "M2": 7, "M3": 8, "M4": 12, "M5": 13, "M6": 2},
 "J5": {"M1": 11, "M2": 2, "M3": 10, "M4": 9, "M5": 12, "M6": 9},
 "J6": {"M1": 1, "M2": 9, "M3": 11, "M4": 11, "M5": 13, "M6": 13},
 "J7": {"M1": 1, "M2": 8, "M3": 11, "M4": 12, "M5": 13, "M6": 13},
 "J8": {"M1": 8, "M2": 13, "M3": 12, "M4": 13, "M5": 3, "M6": 12},
 "J9": {"M1": 9, "M2": 11, "M3": 8, "M4": 2, "M5": 12, "M6": 10},
 "J10": {"M1": 9, "M2": 2, "M3": 7, "M4": 8, "M5": 10, "M6": 8},
 "J11": {"M1": 1, "M2": 10, "M3": 8, "M4": 7, "M5": 13, "M6": 8},
 "J12": {"M1": 11, "M2": 10, "M3": 11, "M4": 13, "M5": 12, "M6": 3},
 "J13": {"M1": 7, "M2": 2, "M3": 13, "M4": 11, "M5": 11, "M6": 9},
 "J14": {"M1": 7, "M2": 7, "M3": 10, "M4": 2, "M5": 11, "M6": 10},
 "J15": {"M1": 10, "M2": 8, "M3": 2, "M4": 9, "M5": 7, "M6": 13},
 "J16": {"M1": 9, "M2": 7, "M3": 3, "M4": 13, "M5": 12, "M6": 13},
 "J17": {"M1": 9, "M2": 11, "M3": 11, "M4": 10, "M5": 3, "M6": 13},
 "J18": {"M1": 1, "M2": 13, "M3": 7, "M4": 10, "M5": 10, "M6": 7},
}

# Section B clearances from the brief (source of truth), reconciled with G.
ELIGIBLE = {
 "J1": ["M3", "M4", "M6"],
 "J2": ["M1", "M3", "M4", "M5"],
 "J3": ["M1", "M2", "M4", "M6"],
 "J4": ["M1", "M2", "M6"],
 "J5": ["M2", "M3"],
 "J6": ["M1", "M2", "M3", "M5"],  # Section G: F waived
 "J7": ["M1", "M2", "M3"],
 "J8": ["M5", "M6"],
 "J9": ["M2", "M4", "M5"],
 "J10": ["M2", "M3", "M6"],
 "J11": ["M1", "M4", "M6"],
 "J12": ["M1", "M4", "M5", "M6"],
 "J13": ["M2", "M5"],
 "J14": ["M2", "M4", "M6"],
 "J15": ["M1", "M3", "M6"],
 "J16": ["M1", "M2", "M3", "M5"],
 "J17": ["M2", "M5"],
 "J18": ["M1", "M2", "M4", "M5"],
}

SEPARATIONS = [("J13", "J14"), ("J17", "J5"), ("J17", "J7"), ("J16", "J17"), ("J17", "J3")]
PRECEDENCE = [("J10", "J16"), ("J15", "J4"), ("J13", "J16"), ("J13", "J8")]  # first on lower tier

# variable index for each (job, machine) pair
var = {}
for j in JOBS:
    for m in ELIGIBLE[j]:
        var[(j, m)] = len(var)
n = len(var)

def v(j, m):
    return var[(j, m)]

c = np.zeros(n)
for (j, m), k in var.items():
    c[k] = COST[j][m]

rows, lo, hi = [], [], []

def add(coeffs, lb, ub):
    row = np.zeros(n)
    for k, a in coeffs:
        row[k] += a
    rows.append(row); lo.append(lb); hi.append(ub)

# every job exactly once
for j in JOBS:
    add([(v(j, m), 1) for m in ELIGIBLE[j]], 1, 1)

# Section A capacity <= 4 per line
for m in MACHINES:
    add([(v(j, m), 1) for j in JOBS if m in ELIGIBLE[j]], 0, 4)

# Section E2: M2 exactly 3
add([(v(j, "M2"), 1) for j in JOBS if "M2" in ELIGIBLE[j]], 3, 3)

# Section C separations
for a, b in SEPARATIONS:
    for m in MACHINES:
        if (a, m) in var and (b, m) in var:
            add([(v(a, m), 1), (v(b, m), 1)], 0, 1)

# Section D tier precedence: tier(A) < tier(B)
for a, b in PRECEDENCE:
    for m in ELIGIBLE[b]:
        lower = [(v(a, m2), 1) for m2 in ELIGIBLE[a] if TIER[m2] < TIER[m]]
        add([(v(b, m), 1)] + [(k, -x) for k, x in lower], -np.inf, 0)

res = milp(c, constraints=LinearConstraint(np.array(rows), lo, hi),
           integrality=np.ones(n), bounds=Bounds(0, 1))
assert res.success, res.message
assign = {j: m for j in JOBS for m in ELIGIBLE[j] if res.x[v(j, m)] > 0.5}
total = sum(COST[j][m] for j, m in assign.items())

# independent verification of every reconciled rule
counts = {m: sum(1 for x in assign.values() if x == m) for m in MACHINES}
assert len(assign) == 18
assert max(counts.values()) <= 4
assert counts["M2"] == 3
for a, b in SEPARATIONS:
    assert assign[a] != assign[b], (a, b)
for a, b in PRECEDENCE:
    assert TIER[assign[a]] < TIER[assign[b]], (a, b, assign[a], assign[b])
for j, m in assign.items():
    assert m in ELIGIBLE[j]

print(json.dumps({"assignment": assign, "objective": total}, indent=2))
print("line counts:", counts)
print("optimal (MILP status):", res.status, res.message)
