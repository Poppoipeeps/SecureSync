# 🚀 SecureSync - Quick Start Guide

## ⚡ Fastest Way to Start

### Windows - Option 1: Batch File (Easiest)
```bash
START_DASHBOARD.bat
```

### Windows - Option 2: PowerShell
```powershell
powershell -ExecutionPolicy Bypass -File START_DASHBOARD.ps1
```

### Manual Commands

```bash
# 1. Install dependencies
pip install flask

# 2. Start main server (Terminal 1)
python server/app.py

# 3. Start dashboard (Terminal 2)
python server/audit_dashboard.py

# 4. Open browser
# http://localhost:5002
```

---

## 🎯 What You'll See

**Dashboard at http://localhost:5002:**

```
🔐 SecureSync Dashboard

📊 Live Statistics
Total Requests: 3
✅ Accepted: 1 | ❌ Rejected: 2
Acceptance Rate: 33.3%

┌─────────────────────────────────────────────┐
│ Log ID │ Timestamp │ Hash   │ Status │ Reason
├─────────────────────────────────────────────┤
│   3    │ 2026-01... │ 7a4f.. │ REJECT │ Sig fail
│   2    │ 2026-01... │ b30b.. │ REJECT │ Sig fail
│   1    │ 2026-01... │ eedd.. │ ACCEPT │ Sig OK
└─────────────────────────────────────────────┘

📤 Send Encrypted Data
[Input field] [Send Secure Data Button]
```

---

## ✅ Verification Checklist

- [ ] Flask installed: `pip install flask`
- [ ] Database has records: Run `python server/test_audit.py`
- [ ] Main server running: `python server/app.py`
- [ ] Dashboard running: `python server/audit_dashboard.py`
- [ ] Browser shows real data (not `{{ stats.total }}`)
- [ ] Statistics display correct numbers
- [ ] Table shows audit logs

---

## 📝 File Structure

```
SecureSync/
├── server/
│   ├── app.py                      (Main server - port 5000)
│   ├── audit_dashboard.py          (Dashboard - port 5002) ← START HERE
│   ├── security.py
│   ├── audit.py
│   ├── database.db                 (SQLite audit database)
│   ├── test_audit.py               (Generate test data)
│   └── templates/
│       └── audit.html              (Jinja2 template)
├── client/
│   ├── client.py
│   └── crypto_utils.py
├── START_DASHBOARD.bat             (Windows batch script)
├── START_DASHBOARD.ps1             (PowerShell script)
├── requirements.txt
└── QUICK_START.md                  (This file)
```

---

## 🔧 Troubleshooting

### "ModuleNotFoundError: No module named 'flask'"
```bash
pip install flask
```

### "Address already in use" on port 5002
```bash
# Find and kill process on port 5002
netstat -ano | findstr :5002
taskkill /PID <PID> /F
```

### No data showing in dashboard
```bash
# Generate test data
python server/test_audit.py

# Verify database
python -c "import sqlite3; conn = sqlite3.connect('server/database.db'); cursor = conn.cursor(); cursor.execute('SELECT COUNT(*) FROM audit_log'); print('Records:', cursor.fetchone()[0])"
```

### Template variables showing as raw text
- This is FIXED ✅
- Make sure you're using the new `audit_dashboard.py` (port 5002)
- NOT the old `SecureSync/dashboard/` folder

---

## 🧪 Testing the System

### Send test data via dashboard form:
1. Open http://localhost:5002
2. Enter "Test message" in the form
3. Click "Send Secure Data"
4. Page refreshes with new log entry

### Send test data via Python client:
```bash
python client/client.py
```

### Send test data via curl:
```bash
# First generate a message with the client, then send it:
curl -X POST http://localhost:5000/receive-data \
  -H "Content-Type: application/json" \
  -d '{
    "ciphertext": "...",
    "nonce": "...",
    "signature": "...",
    "public_key": "..."
  }'
```

---

## 📊 Dashboard Features

✅ **Real-time Audit Logs** - Database queries on every page load  
✅ **Live Statistics** - Total, accepted, rejected counts  
✅ **Jinja2 Rendering** - Variables rendered server-side  
✅ **Auto-refresh** - Page refreshes every 5 seconds  
✅ **Responsive Design** - Works on mobile/desktop  
✅ **Encrypted Data Form** - Send secure messages directly  
✅ **Color-coded Status** - Green (accepted), Red (rejected)  

---

## 🔐 Security

- **AES-256-GCM** encryption on all messages
- **RSA-2048** digital signatures
- **SHA-256** payload hashing for tamper detection
- **SQLite** persistent audit trail
- **Non-repudiation** - All attempts logged

---

## 📚 Learn More

- **INTEGRATION_GUIDE.md** - Complete system architecture
- **DASHBOARD_SETUP_GUIDE.md** - Detailed setup instructions
- **server/AUDIT_DOCUMENTATION.md** - Audit API reference

---

## 🎉 You're Ready!

```bash
# Start the dashboard:
python server/audit_dashboard.py

# Open in browser:
# http://localhost:5002
```

**That's it!** 🚀

The dashboard will display real audit logs from your database with live statistics and Jinja2 template rendering working perfectly.
