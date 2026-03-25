# MMCC Student Complaint Box — Setup Guide

## Project Structure

```
mmcc-complaint-box/
├── index.html           ← Main complaint submission page (your original)
├── login.html           ← Student + Admin login
├── register.html        ← Student registration
├── track.html           ← Track complaint by ticket ID
├── admin_dashboard.html ← Admin view & manage all complaints
├── app.py               ← Flask backend (all API routes)
└── schema.sql           ← PostgreSQL database setup
```

---

## Step 1 — Install Python dependencies

```bash
pip install flask psycopg2-binary werkzeug
```

---

## Step 2 — Set up PostgreSQL database

Open **psql** or **pgAdmin** and run:

```sql
CREATE DATABASE mmcc_complaints;
```

Then connect to it and run the schema:

```bash
psql -U postgres -d mmcc_complaints -f schema.sql
```

---

## Step 3 — Create admin password

Run this in Python:

```python
from werkzeug.security import generate_password_hash
print(generate_password_hash('your_admin_password'))
```

Copy the output and paste it into `schema.sql` in the admin INSERT, then re-run that line in psql:

```sql
INSERT INTO admins (username, password_hash, full_name)
VALUES ('admin', 'PASTE_HASH_HERE', 'System Administrator')
ON CONFLICT (username) DO NOTHING;
```

---

## Step 4 — Configure database in app.py

Edit the `DB_CONFIG` section in `app.py`:

```python
DB_CONFIG = {
    'host':     'localhost',
    'port':     5432,
    'dbname':   'mmcc_complaints',
    'user':     'postgres',        ← your PostgreSQL username
    'password': 'your_password',   ← your PostgreSQL password
}
```

---

## Step 5 — Connect complaint form to Flask

In your **index.html**, update the `submitComplaint()` function to POST to Flask instead of using local JS array. Replace the `submitComplaint()` function body with:

```javascript
function submitComplaint() {
  const anon = document.getElementById('anonToggle').checked;
  const payload = {
    name:                anon ? 'Anonymous' : document.getElementById('stuName').value.trim(),
    roll:                anon ? '' : document.getElementById('stuRoll').value.trim(),
    dept:                document.getElementById('stuDept').value,
    year:                document.getElementById('stuYear').value,
    category:            document.querySelector('input[name="cat"]:checked')?.value,
    priority:            document.querySelector('input[name="prio"]:checked')?.value || 'Low',
    description:         document.getElementById('compText').value.trim(),
    expected_resolution: document.getElementById('resolution').value.trim(),
    incident_date:       document.getElementById('incidentDate').value,
    is_anonymous:        anon,
  };

  fetch('/complaint', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
  .then(r => r.json())
  .then(data => {
    if (data.success) {
      document.getElementById('ticketId').textContent = `TICKET #${data.ticket_id}`;
      ['step1','step2','step3'].forEach(s => document.getElementById(s).style.display='none');
      document.querySelector('.steps').style.display='none';
      document.getElementById('successPanel').style.display='block';
    } else {
      alert('Error: ' + (data.message || 'Submission failed.'));
    }
  });
}
```

---

## Step 6 — Run the app

```bash
python app.py
```

Open your browser: **http://localhost:5000**

---

## Pages & Navigation

| Page                  | URL                             | Who accesses |
|-----------------------|---------------------------------|--------------|
| Complaint Box         | `/`                             | Students     |
| Login                 | `/login.html`                   | All          |
| Register              | `/register.html`                | Students     |
| Track Complaint       | `/track.html`                   | Students     |
| Admin Dashboard       | `/admin_dashboard.html`         | Admin only   |

---

## API Endpoints Summary

| Method | Route                          | Description                |
|--------|--------------------------------|----------------------------|
| POST   | `/register`                    | Register new student       |
| POST   | `/login`                       | Login (student or admin)   |
| POST   | `/logout`                      | Logout                     |
| POST   | `/complaint`                   | Submit a complaint         |
| GET    | `/track?ticket=MMCC-0001`      | Track complaint by ticket  |
| GET    | `/my-complaints`               | Get student's complaints   |
| GET    | `/admin/complaints`            | Admin: get all complaints  |
| PUT    | `/admin/complaint/<id>`        | Admin: update status/reply |
| GET    | `/admin/stats`                 | Admin: dashboard stats     |
