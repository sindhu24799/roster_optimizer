import pandas as pd
from ortools.sat.python import cp_model

def generate_roster(file, group_size=4, min_per_guide=6, max_per_guide=10):

    df = pd.read_csv(file)
    students = list(df['name'])

    guides = ["Guide1", "Guide2", "Guide3"]

    model = cp_model.CpModel()

    n_students = len(students)
    n_guides = len(guides)

    # decision variable
    assign = {}

    for i in range(n_students):
        for j in range(n_guides):
            assign[(i,j)] = model.NewBoolVar(f'student_{i}_guide_{j}')

    # each student must have one guide
    for i in range(n_students):
        model.Add(sum(assign[(i,j)] for j in range(n_guides)) == 1)

    # guide capacity constraint
    for j in range(n_guides):
        model.Add(sum(assign[(i,j)] for i in range(n_students)) >= min_per_guide)
        model.Add(sum(assign[(i,j)] for i in range(n_students)) <= max_per_guide)

    solver = cp_model.CpSolver()
    solver.Solve(model)

    results = []

    for i in range(n_students):
        for j in range(n_guides):
            if solver.Value(assign[(i,j)]) == 1:
                group = (i // group_size) + 1
                results.append({
                    "Student": students[i],
                    "Guide": guides[j],
                    "Group": f"G{group}"
                })

    return results