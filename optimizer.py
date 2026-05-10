import pandas as pd
from ortools.sat.python import cp_model


def generate_roster(file_path, guides=None, group_size=4,
                    min_per_guide=None, max_per_guide=None,
                    balance_branches=True):
    """
    Generate an optimized student-guide roster using constraint programming.

    Args:
        file_path:        Path to the student CSV (columns: id, name, branch).
        guides:           List of guide names. Defaults to auto-generated names.
        group_size:       Target number of students per study group.
        min_per_guide:    Minimum students per guide (auto-calculated if None).
        max_per_guide:    Maximum students per guide (auto-calculated if None).
        balance_branches: Try to distribute branches evenly across guides.

    Returns:
        dict with keys:
            results   – list of assignment dicts
            conflicts – list of warning strings
            stats     – summary statistics dict
    """

    # ── Load & validate CSV ──────────────────────────────────────────────
    try:
        df = pd.read_csv(file_path)
    except Exception as e:
        return _error(f"Could not read CSV file: {e}")

    required_cols = {'name'}
    if not required_cols.issubset(set(df.columns)):
        return _error(
            f"CSV must contain columns: {', '.join(required_cols)}. "
            f"Found: {', '.join(df.columns)}"
        )

    df = df.dropna(subset=['name'])
    students = list(df['name'])
    branches = list(df['branch']) if 'branch' in df.columns else ['General'] * len(df)
    n_students = len(students)

    if n_students == 0:
        return _error("CSV contains no student records.")

    # ── Guides setup ─────────────────────────────────────────────────────
    if guides is None or len(guides) == 0:
        n_guides = max(1, n_students // 8)          # ~8 students per guide
        guides = [f"Guide {i+1}" for i in range(n_guides)]

    n_guides = len(guides)

    # ── Auto-calculate capacity bounds ───────────────────────────────────
    if min_per_guide is None:
        min_per_guide = max(1, n_students // n_guides - 2)
    if max_per_guide is None:
        max_per_guide = n_students // n_guides + 3

    # Sanity: ensure feasibility is at least possible
    if min_per_guide * n_guides > n_students:
        min_per_guide = n_students // n_guides
    if max_per_guide * n_guides < n_students:
        max_per_guide = (n_students + n_guides - 1) // n_guides

    # ── Build CP-SAT model ───────────────────────────────────────────────
    model = cp_model.CpModel()

    # Decision variables: assign[i][j] == 1  ⟹  student i → guide j
    assign = {}
    for i in range(n_students):
        for j in range(n_guides):
            assign[(i, j)] = model.NewBoolVar(f'student_{i}_guide_{j}')

    # Each student is assigned to exactly one guide
    for i in range(n_students):
        model.Add(sum(assign[(i, j)] for j in range(n_guides)) == 1)

    # Guide capacity constraints
    for j in range(n_guides):
        total = sum(assign[(i, j)] for i in range(n_students))
        model.Add(total >= min_per_guide)
        model.Add(total <= max_per_guide)

    # ── Optional: branch diversity objective ─────────────────────────────
    unique_branches = sorted(set(branches))

    if balance_branches and len(unique_branches) > 1:
        # Minimise the max imbalance of any branch across guides
        branch_idx = {b: idx for idx, b in enumerate(unique_branches)}
        max_diff = model.NewIntVar(0, n_students, 'max_branch_diff')

        for b in unique_branches:
            b_students = [i for i, br in enumerate(branches) if br == b]
            counts = []
            for j in range(n_guides):
                c = model.NewIntVar(0, len(b_students), f'cnt_{b}_{j}')
                model.Add(c == sum(assign[(i, j)] for i in b_students))
                counts.append(c)
            for c in counts:
                model.Add(max_diff >= c - counts[0])
                model.Add(max_diff >= counts[0] - c)

        model.Minimize(max_diff)

    # ── Solve ────────────────────────────────────────────────────────────
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    status = solver.Solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return _error(
            f"No feasible roster found. Try adjusting guide count or capacity "
            f"constraints. (Students: {n_students}, Guides: {n_guides}, "
            f"Min/Guide: {min_per_guide}, Max/Guide: {max_per_guide})"
        )

    # ── Build results ────────────────────────────────────────────────────
    results = []
    guide_groups = {j: [] for j in range(n_guides)}

    for i in range(n_students):
        for j in range(n_guides):
            if solver.Value(assign[(i, j)]) == 1:
                guide_groups[j].append(i)

    # Assign group numbers within each guide
    for j in range(n_guides):
        members = guide_groups[j]
        for idx, i in enumerate(members):
            group_num = (idx // group_size) + 1
            results.append({
                "Student": students[i],
                "Branch": branches[i],
                "Guide": guides[j],
                "Group": f"G{group_num}"
            })

    # ── Conflict / warning report ────────────────────────────────────────
    conflicts = []
    for j in range(n_guides):
        count = len(guide_groups[j])
        if count < min_per_guide:
            conflicts.append(
                f"{guides[j]} has only {count} students "
                f"(minimum was {min_per_guide})"
            )
        if count > max_per_guide:
            conflicts.append(
                f"{guides[j]} has {count} students "
                f"(maximum was {max_per_guide})"
            )

    if status == cp_model.FEASIBLE:
        conflicts.append("Solution is feasible but may not be fully optimal.")

    # ── Stats ────────────────────────────────────────────────────────────
    stats = {
        "total_students": n_students,
        "total_guides": n_guides,
        "group_size": group_size,
        "branches": len(unique_branches),
        "status": "Optimal" if status == cp_model.OPTIMAL else "Feasible",
        "guide_distribution": {
            guides[j]: len(guide_groups[j]) for j in range(n_guides)
        }
    }

    return {"results": results, "conflicts": conflicts, "stats": stats}


def _error(message):
    """Return a standardised error response."""
    return {"results": [], "conflicts": [message], "stats": {}, "error": message}