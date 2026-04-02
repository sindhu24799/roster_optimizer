import pandas as pd
from ortools.sat.python import cp_model

def generate_roster(file, group_size=4, min_per_guide=6, max_per_guide=10):

    df = pd.read_csv(file)
    students = list(df['name'])

    guides = ["Guide1", "Guide2", "Guide3"]

    model = cp_model.CpModel()

    n_students = len(students)
    n_guides = len(guides)

    assign = {}

    # create variables
    for i in range(n_students):
        for j in range(n_guides):
            assign[(i,j)] = model.NewBoolVar(f'student_{i}_guide_{j}')

    # each student gets exactly one guide
    for i in range(n_students):
        model.Add(sum(assign[(i,j)] for j in range(n_guides)) == 1)

    # guide capacity constraints
    for j in range(n_guides):
        total_students = sum(assign[(i,j)] for i in range(n_students))

        model.Add(total_students >= min_per_guide)
        model.Add(total_students <= max_per_guide)

    solver = cp_model.CpSolver()
    solver.Solve(model)

    results = []
    conflicts = []

    # build result
    for i in range(n_students):
        for j in range(n_guides):

            if solver.Value(assign[(i,j)]) == 1:

                group = (i // group_size) + 1

                results.append({
                    "Student": students[i],
                    "Guide": guides[j],
                    "Group": f"G{group}"
                })

    # check conflicts
    for j in range(n_guides):

        assigned_count = sum(
            solver.Value(assign[(i,j)]) for i in range(n_students)
        )

        if assigned_count < min_per_guide:
            conflicts.append(
                f"{guides[j]} has only {assigned_count} students (minimum {min_per_guide})"
            )

        if assigned_count > max_per_guide:
            conflicts.append(
                f"{guides[j]} has {assigned_count} students (maximum {max_per_guide})"
            )

    return results, conflicts