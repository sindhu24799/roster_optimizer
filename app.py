from flask import Flask, render_template, request
from optimizer import generate_roster
import pandas as pd

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():

    file = request.files['file']
    group_size = int(request.form['group_size'])

    file.save("students.csv")

    result = generate_roster("students.csv", group_size)

    df = pd.DataFrame(result)

    return render_template('result.html',
                           tables=[df.to_html(classes='data')],
                           titles=df.columns.values)

if __name__ == "__main__":
    app.run(debug=True,port=5001)




@app.route('/generate', methods=['POST'])
def generate():

    file = request.files['file']
    group_size = int(request.form['group_size'])

    file.save("students.csv")

    result, conflicts = generate_roster(
        "students.csv",
        group_size
    )

    df = pd.DataFrame(result)

    return render_template(
        'result.html',
        tables=[df.to_html(classes='data')],
        conflicts=conflicts
    )