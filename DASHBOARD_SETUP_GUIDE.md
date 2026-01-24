# SecureSync Audit Dashboard - Setup & Usage Guide

## 🎯 What Was Fixed

The Jinja2 template variables (e.g., `{{ stats.total }}`, `{% for log in logs %}`) were appearing as raw text instead of rendering. This was because:

1. ❌ **Old Setup**: HTML files served statically (browser shows raw template code)
2. ✅ **New Setup**: Dedicated Flask app renders templates server-side with real data

---

## 📦 Installation

### 1. Install Required Dependencies

```bash
pip install flask cryptography python-dotenv
```

### 2. Verify Files Are in Place

```
✅ server/audit_dashboard.py          (NEW - Flask app)
✅ server/templates/audit.html        (NEW - Jinja2 template)
✅ server/database.db                 (Existing SQLite DB)
✅ client/crypto_utils.py             (For encryption)
```

---

## 🚀 Running the Dashboard

### Step 1: Start Main Server (Port 5000)

In **Terminal 1**:

```bash
cd c:\Users\prath\OneDrive\Desktop\HACKATHON\SecureSync
python server/app.py
```

**Output:**
```
[INFO] Starting SecureSync Flask server...
 * Running on http://localhost:5000
```

### Step 2: Start Audit Dashboard (Port 5002)

In **Terminal 2**:

```bash
cd c:\Users\prath\OneDrive\Desktop\HACKATHON\SecureSync
python server/audit_dashboard.py
```

**Output:**
```
[INFO] SecureSync Audit Dashboard
[INFO] Database: server/database.db
[INFO] Starting on http://localhost:5002
 * Running on http://localhost:5002
```

### Step 3: Open Dashboard in Browser

**Open:** `http://localhost:5002`

**You should see:**
- ✅ Statistics dropdown with real numbers
- ✅ Audit logs table with actual database records
- ✅ "Total Requests: 3" (or whatever count is in your database)
- ✅ Color-coded status (green=ACCEPTED, red=REJECTED)

---

## 🧪 Testing

### Option A: Use Dashboard Form

1. Open `http://localhost:5002`
2. Scroll to "📤 Send Encrypted Data" section
3. Enter: "Test message 123"
4. Click "Send Secure Data"
5. Page refreshes and shows new log entry

### Option B: Run Python Client

In **Terminal 3**:

```bash
python client/client.py
```

**Result:** Client encrypts data, sends to server, audit log created

### Option C: Use curl

```bash
# First, run client to generate a secure message
python client/client.py

# Then send via curl (requires the secure_message JSON from output)
curl -X POST http://localhost:5000/receive-data \
  -H "Content-Type: application/json" \
  -d '{"ciphertext":"...", "nonce":"...", "signature":"...", "public_key":"..."}'
```

---

## 📊 How the Dashboard Works

```
┌──────────────────────────┐
│  Browser Request         │
│  GET http://....:5002/   │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────────────────────┐
│  Flask App (audit_dashboard.py)          │
│                                          │
│  @app.route('/')                         │
│  def audit_dashboard():                  │
│    logs = get_audit_logs()      ────┐   │
│    stats = get_audit_stats()    ────┤   │
│    return render_template(...)  ────┤   │
└──────────────────────────────────────┼──┘
                                       │
                    ┌──────────────────┘
                    │
                    ▼
         ┌──────────────────────┐
         │ SQLite Database      │
         │ (database.db)        │
         │                      │
         │ audit_log table:     │
         │ - id                 │
         │ - timestamp          │
         │ - payload_hash       │
         │ - status             │
         │ - reason             │
         └──────────────────────┘
                    │
         ┌──────────┘
         │
         ▼
┌─────────────────────────────────────┐
│ Jinja2 Template (audit.html)        │
│                                     │
│ {{ stats.total }}        ← RENDERED │
│ {% for log in logs %}    ← EXECUTED │
│   <tr>                               │
│     <td>{{ log.id }}</td> ← RENDERED │
│   </tr>                              │
│ {% endfor %}             ← EXECUTED │
└─────────────────────────────────────┘
         │
         ▼
┌──────────────────────────┐
│ HTML with Real Data      │
│ Sent to Browser          │
│                          │
│ ✅ Total Requests: 3     │
│ ✅ Accepted: 1           │
│ ✅ Rejected: 2           │
│ ✅ [Table of logs]       │
└──────────────────────────┘
```

---

## 🔍 Verify Jinja2 Rendering is Working

### Check 1: View Page Source

1. Open `http://localhost:5002`
2. Right-click → "View Page Source"
3. **Should see:**
   ```html
   <p>📈 Total Requests: <strong>3</strong></p>
   <p>✅ Accepted: <span style="color: green;"><strong>1</strong></span></p>
   <p>❌ Rejected: <span style="color: red;"><strong>2</strong></span></p>
   ```
4. **NOT see:** `{{ stats.total }}` (raw template syntax)

### Check 2: View Network Tab

1. Open `http://localhost:5002`
2. Press F12 → Network tab
3. Click on first request (document)
4. In Response tab, look for `<table>` with actual data
5. Should see `<td>1</td>` (actual log IDs), not `{{ log.id }}`

### Check 3: Query Database Directly

```bash
sqlite3 server/database.db "SELECT COUNT(*) FROM audit_log;"
```

Should return: `3` (or your record count)

---

## 📋 API Endpoints

### GET http://localhost:5002/
**Renders audit dashboard with Jinja2 template**

Response: HTML page with live data

---

### GET http://localhost:5002/api/logs?limit=10
**Get audit logs as JSON**

Response:
```json
{
  "status": "success",
  "count": 3,
  "logs": [
    {
      "id": 3,
      "timestamp": "2026-01-24T16:15:32",
      "payload_hash": "7a4f8c9e...",
      "status": "REJECTED",
      "reason": "Signature verification failed"
    },
    ...
  ]
}
```

---

### GET http://localhost:5002/api/stats
**Get audit statistics as JSON**

Response:
```json
{
  "status": "success",
  "stats": {
    "total": 3,
    "accepted": 1,
    "rejected": 2,
    "acceptance_rate": "33.3%"
  }
}
```

---

### POST http://localhost:5002/send-data
**Encrypt data and prepare for sending to main server**

Request:
```json
{
  "data": "Sensitive information to encrypt"
}
```

Response:
```json
{
  "status": "success",
  "message": "Data encrypted and ready to send to secure server",
  "secure_message": {
    "ciphertext": "base64_data...",
    "nonce": "base64_nonce...",
    "signature": "base64_sig...",
    "public_key": "PEM_KEY..."
  }
}
```

---

## 🐛 Troubleshooting

### Problem: "ModuleNotFoundError: No module named 'flask'"

**Solution:**
```bash
pip install flask
```

### Problem: "Unable to locate template 'audit.html'"

**Solution:**
- Check file exists: `server/templates/audit.html`
- Make sure Flask is initialized with correct `template_folder` parameter
- Current code: `Flask(__name__, template_folder=str(Path(__file__).parent / 'templates'))`

### Problem: Table shows "No audit logs yet"

**Possible Causes:**

1. **Database is empty**
   ```bash
   python server/test_audit.py    # Generate test data
   ```

2. **Database path is wrong**
   ```bash
   python -c "from server.audit_dashboard import DB_PATH; print(DB_PATH)"
   ```

3. **Database locked**
   - Make sure only one Flask app writes to it at a time
   - Can have multiple readers

### Problem: Statistics show 0/0/0

**Solution:**
```bash
# Verify database has data
sqlite3 server/database.db "SELECT * FROM audit_log LIMIT 5;"
```

### Problem: Page not auto-refreshing

The page has `<meta http-equiv="refresh" content="5">` which refreshes every 5 seconds. If you need live updates without page refresh:

Replace in `audit.html`:
```javascript
// Add this to fetch new data every 5 seconds
setInterval(() => {
    fetch('/api/stats')
        .then(r => r.json())
        .then(data => {
            // Update stats on page
            document.querySelector('...').textContent = data.stats.total;
        });
}, 5000);
```

---

## 📝 File Structure

```
server/
├── app.py                       # Main secure server
├── audit_dashboard.py           # Audit dashboard Flask app (PORT 5002)
├── security.py                  # Security validation
├── audit.py                     # Audit logging module
├── database.db                  # SQLite audit database
├── test_audit.py                # Test data generator
├── templates/
│   └── audit.html               # Jinja2 template (renders with real data)
└── AUDIT_DOCUMENTATION.md
```

---

## ✅ Verification Checklist

- [ ] Dependencies installed: `pip install flask cryptography python-dotenv`
- [ ] Main server running: `python server/app.py`
- [ ] Dashboard running: `python server/audit_dashboard.py`
- [ ] Browser shows real data, not `{{ stats.total }}`
- [ ] Statistics button shows correct numbers
- [ ] Table displays audit logs from database
- [ ] Page auto-refreshes every 5 seconds
- [ ] Form submits data successfully
- [ ] Status colors (green/red) display correctly

---

## 🎉 You're Done!

The audit dashboard is now fully functional with:
- ✅ Flask rendering (no raw template code)
- ✅ Jinja2 template variables properly resolved
- ✅ Live database queries
- ✅ Real audit logs displayed
- ✅ Statistics computed server-side
- ✅ Encrypted data submission form

**Dashboard URL:** `http://localhost:5002`
