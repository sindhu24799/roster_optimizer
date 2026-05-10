import os
import io
from flask import (Flask, render_template, request,
                   redirect, url_for, flash, send_file, session)
from optimizer import generate_roster
import pandas as pd

app = Flask(__name__)
app.secret_key = os.urandom(24)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.route('/')
def index():
    """Landing page with the upload form."""
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    """Process the uploaded CSV and generate an optimised roster."""

    # ── Validate file upload ─────────────────────────────────────────
    if 'file' not in request.files or request.files['file'].filename == '':
        flash("Please upload a CSV file.", "error")
        return redirect(url_for('index'))

    file = request.files['file']
    if not file.filename.lower().endswith('.csv'):
        flash("Only .csv files are accepted.", "error")
        return redirect(url_for('index'))

    file_path = os.path.join(UPLOAD_DIR, 'students.csv')
    file.save(file_path)

    # ── Collect form parameters ──────────────────────────────────────
    try:
        group_size = int(request.form.get('group_size', 4))
        if group_size < 1:
            raise ValueError
    except (ValueError, TypeError):
        flash("Group size must be a positive integer.", "error")
        return redirect(url_for('index'))

    # Guide names (comma-separated, optional)
    raw_guides = request.form.get('guides', '').strip()
    guides = [g.strip() for g in raw_guides.split(',') if g.strip()] or None

    # Optional capacity overrides
    min_pg = request.form.get('min_per_guide', '').strip()
    max_pg = request.form.get('max_per_guide', '').strip()
    min_per_guide = int(min_pg) if min_pg else None
    max_per_guide = int(max_pg) if max_pg else None

    # ── Run optimiser ────────────────────────────────────────────────
    output = generate_roster(
        file_path,
        guides=guides,
        group_size=group_size,
        min_per_guide=min_per_guide,
        max_per_guide=max_per_guide
    )

    if output.get('error'):
        flash(output['error'], "error")
        return redirect(url_for('index'))

    # Store results in session for CSV export
    session['last_results'] = output['results']

    return render_template(
        'result.html',
        results=output['results'],
        conflicts=output['conflicts'],
        stats=output['stats']
    )


@app.route('/export')
def export_csv():
    """Download the last generated roster as a CSV file."""
    results = session.get('last_results')
    if not results:
        flash("No roster to export. Generate one first.", "error")
        return redirect(url_for('index'))

    df = pd.DataFrame(results)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)

    return send_file(
        buf,
        mimetype='text/csv',
        as_attachment=True,
        download_name='roster.csv'
    )


if __name__ == "__main__":
    app.run(debug=True, port=5001)