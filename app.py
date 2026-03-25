"""
MMCC Student Complaint Box — Flask Backend
Run: python app.py
Requires: pip install flask psycopg2-binary werkzeug flask-session
"""

from flask import Flask, request, jsonify, session, send_from_directory
import psycopg2
import psycopg2.extras
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os
import datetime

app = Flask(__name__, static_folder='.')
app.secret_key = 'mmcc_secret_change_this_in_production'

# ─── DB CONFIG ─────────────────────────────────────────────────────────────────
DB_CONFIG = {
    'host':     'localhost',
    'port':     5432,
    'dbname':   'mmcc_complaints',
    'user':     'postgres',          # change to your PostgreSQL username
    'password': 'your_password',     # change to your PostgreSQL password
}

def get_db():
    """Get a database connection."""
    conn = psycopg2.connect(**DB_CONFIG)
    return conn


# ─── AUTH HELPERS ───────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Not authenticated'}), 401
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated


# ─── STATIC PAGES ──────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory('.', filename)


# ─── AUTH ROUTES ────────────────────────────────────────────────────────────────
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    required = ['first_name', 'last_name', 'email', 'password', 'roll_number', 'department', 'year']
    for field in required:
        if not data.get(field):
            return jsonify({'success': False, 'message': f'Missing field: {field}'})

    hashed_pw = generate_password_hash(data['password'])

    try:
        conn = get_db()
        cur  = conn.cursor()

        # Check for duplicate
        cur.execute("SELECT id FROM students WHERE email = %s OR roll_number = %s",
                    (data['email'], data['roll_number']))
        if cur.fetchone():
            return jsonify({'success': False, 'message': 'Email or Roll Number already registered.'})

        cur.execute("""
            INSERT INTO students (first_name, last_name, email, password_hash, roll_number, department, year, phone)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id
        """, (
            data['first_name'], data['last_name'], data['email'], hashed_pw,
            data['roll_number'], data['department'], data['year'], data.get('phone', '')
        ))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({'success': True, 'message': 'Registration successful.'})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    identifier = data.get('identifier', '').strip()
    password   = data.get('password', '')
    role       = data.get('role', 'student')

    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        if role == 'admin':
            cur.execute("SELECT * FROM admins WHERE username = %s", (identifier,))
            admin = cur.fetchone()
            if admin and check_password_hash(admin['password_hash'], password):
                session['user_id'] = admin['id']
                session['role']    = 'admin'
                session['name']    = admin['username']
                cur.close(); conn.close()
                return jsonify({'success': True})
            cur.close(); conn.close()
            return jsonify({'success': False, 'message': 'Invalid admin credentials.'})

        else:
            cur.execute("SELECT * FROM students WHERE email = %s OR roll_number = %s",
                        (identifier, identifier))
            student = cur.fetchone()
            if student and check_password_hash(student['password_hash'], password):
                session['user_id'] = student['id']
                session['role']    = 'student'
                session['name']    = student['first_name'] + ' ' + student['last_name']
                cur.close(); conn.close()
                return jsonify({'success': True})
            cur.close(); conn.close()
            return jsonify({'success': False, 'message': 'Invalid credentials. Please try again.'})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})


# ─── COMPLAINT ROUTES ────────────────────────────────────────────────────────────
@app.route('/complaint', methods=['POST'])
def submit_complaint():
    data = request.get_json()

    # Generate ticket ID
    try:
        conn = get_db()
        cur  = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM complaints")
        count = cur.fetchone()[0]
        ticket_id = f"MMCC-{str(count + 1).zfill(4)}"

        is_anonymous = data.get('is_anonymous', False)
        student_id   = session.get('user_id') if not is_anonymous else None

        cur.execute("""
            INSERT INTO complaints
              (ticket_id, student_id, student_name, roll_number, department, year,
               category, priority, description, expected_resolution,
               incident_date, is_anonymous, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Pending')
            RETURNING id
        """, (
            ticket_id,
            student_id,
            'Anonymous' if is_anonymous else data.get('name', ''),
            '' if is_anonymous else data.get('roll', ''),
            data.get('dept', ''),
            data.get('year', ''),
            data.get('category', ''),
            data.get('priority', 'Low'),
            data.get('description', ''),
            data.get('expected_resolution', ''),
            data.get('incident_date', None),
            is_anonymous,
        ))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({'success': True, 'ticket_id': ticket_id})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/track', methods=['GET'])
def track_complaint():
    ticket = request.args.get('ticket', '').strip().upper()
    if not ticket:
        return jsonify({'found': False})

    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT ticket_id, category, priority, description, status,
                   department, year, incident_date, expected_resolution,
                   admin_reply, is_anonymous,
                   submitted_at, reviewed_at, resolved_at
            FROM complaints WHERE ticket_id = %s
        """, (ticket,))
        row = cur.fetchone()
        cur.close(); conn.close()

        if not row:
            return jsonify({'found': False})

        result = dict(row)
        # Convert datetimes to strings
        for key in ['submitted_at', 'reviewed_at', 'resolved_at']:
            if result[key]:
                result[key] = result[key].isoformat()

        result['found'] = True
        return jsonify(result)

    except Exception as e:
        return jsonify({'found': False, 'error': str(e)})


@app.route('/my-complaints', methods=['GET'])
@login_required
def my_complaints():
    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT ticket_id, category, priority, status, submitted_at, admin_reply
            FROM complaints WHERE student_id = %s ORDER BY submitted_at DESC
        """, (session['user_id'],))
        rows = cur.fetchall()
        cur.close(); conn.close()

        complaints = []
        for r in rows:
            d = dict(r)
            if d['submitted_at']:
                d['submitted_at'] = d['submitted_at'].isoformat()
            complaints.append(d)

        return jsonify({'complaints': complaints})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ─── ADMIN ROUTES ────────────────────────────────────────────────────────────────
@app.route('/admin/complaints', methods=['GET'])
@login_required
@admin_required
def admin_get_complaints():
    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT id, ticket_id, student_name, roll_number, department, year,
                   category, priority, description, status, admin_reply,
                   is_anonymous, incident_date, expected_resolution,
                   submitted_at, reviewed_at, resolved_at
            FROM complaints ORDER BY submitted_at DESC
        """)
        rows = cur.fetchall()
        cur.close(); conn.close()

        complaints = []
        for r in rows:
            d = dict(r)
            for key in ['submitted_at', 'reviewed_at', 'resolved_at']:
                if d[key]:
                    d[key] = d[key].isoformat()
            complaints.append(d)

        return jsonify({'complaints': complaints})

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/admin/complaint/<int:complaint_id>', methods=['PUT'])
@login_required
@admin_required
def admin_update_complaint(complaint_id):
    data   = request.get_json()
    status = data.get('status', 'Pending')
    reply  = data.get('admin_reply', '')

    try:
        conn = get_db()
        cur  = conn.cursor()

        now = datetime.datetime.utcnow()
        reviewed_at = now if status == 'In Review' else None
        resolved_at = now if status in ('Resolved', 'Rejected') else None

        cur.execute("""
            UPDATE complaints
            SET status = %s,
                admin_reply = %s,
                reviewed_at = COALESCE(reviewed_at, %s),
                resolved_at = %s,
                updated_at  = NOW()
            WHERE id = %s
        """, (status, reply, reviewed_at, resolved_at, complaint_id))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({'success': True})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/admin/stats', methods=['GET'])
@login_required
@admin_required
def admin_stats():
    try:
        conn = get_db()
        cur  = conn.cursor()
        cur.execute("""
            SELECT
              COUNT(*) AS total,
              COUNT(*) FILTER (WHERE status = 'Pending')   AS pending,
              COUNT(*) FILTER (WHERE status = 'In Review') AS in_review,
              COUNT(*) FILTER (WHERE status = 'Resolved')  AS resolved,
              COUNT(*) FILTER (WHERE priority = 'Urgent')  AS urgent
            FROM complaints
        """)
        row = cur.fetchone()
        cur.close(); conn.close()
        return jsonify({
            'total': row[0], 'pending': row[1],
            'in_review': row[2], 'resolved': row[3], 'urgent': row[4]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ─── RUN ────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True, port=5000)
