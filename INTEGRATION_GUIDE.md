# SecureSync - Complete Integration Guide

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     SECURESYNC ECOSYSTEM                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────────────┐      ┌──────────────────────┐          │
│  │  CLIENT APPLICATION │      │  DASHBOARD (PORT 5001)          │
│  │  (client/client.py) │      │  (SecureSync/dashboard/)        │
│  │                     │      │                      │          │
│  │  • AES-256 Encrypt  │      │  • Live Audit Logs   │          │
│  │  • RSA Sign         │      │  • Statistics        │          │
│  │  • Generate Keys    │      │  • Send Encrypted    │          │
│  └──────────┬──────────┘      │    Data Form         │          │
│             │                 └──────────┬───────────┘          │
│             │                            │                      │
│             └───────────┬────────────────┘                      │
│                         │                                       │
│                         ▼                                       │
│  ┌────────────────────────────────────────────┐                │
│  │  MAIN SERVER (PORT 5000)                   │                │
│  │  (server/app.py)                           │                │
│  │                                            │                │
│  │  POST /receive-data                        │                │
│  │  ├─ security_check()                       │                │
│  │  │  ├─ Validate JSON                       │                │
│  │  │  ├─ Check required fields               │                │
│  │  │  └─ audit_secure_message()              │                │
│  │  │     ├─ Verify RSA signature             │                │
│  │  │     └─ Log to database                  │                │
│  │  └─ Process verified data                  │                │
│  └────────────────────────────────────────────┘                │
│             │                                                  │
│             ▼                                                  │
│  ┌────────────────────────────────────────────┐                │
│  │  AUDIT SYSTEM (server/audit.py)            │                │
│  │                                            │                │
│  │  • compute_payload_hash()                  │                │
│  │  • audit_secure_message()                  │                │
│  │  • log_event()                             │                │
│  │  • get_audit_summary()                     │                │
│  │  • view_audit_logs()                       │                │
│  └────────────────┬─────────────────────────┘                 │
│                   │                                            │
│                   ▼                                            │
│  ┌────────────────────────────────────────────┐                │
│  │  SQLITE DATABASE (server/database.db)      │                │
│  │                                            │                │
│  │  audit_log table:                          │                │
│  │  • id (Primary Key)                        │                │
│  │  • timestamp (UTC ISO)                     │                │
│  │  • payload_hash (SHA-256)                  │                │
│  │  • status (ACCEPTED/REJECTED)              │                │
│  │  • reason (Details)                        │                │
│  └────────────────────────────────────────────┘                │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
SecureSync/
├── client/
│   ├── crypto_utils.py          # AES-256 & RSA-2048 utilities
│   └── client.py                # Client application
│
├── server/
│   ├── app.py                   # Main Flask server (PORT 5000)
│   ├── security.py              # Security validation module
│   ├── audit.py                 # Audit logging & tamper detection
│   ├── database.db              # SQLite audit database
│   ├── test_audit.py            # Test suite
│   └── AUDIT_DOCUMENTATION.md   # Audit API docs
│
├── SecureSync/
│   └── dashboard/
│       ├── app.py               # Dashboard Flask server (PORT 5000)
│       └── templates/
│           ├── index.html       # Main dashboard page
│           └── addwhitelist.html # IP whitelist page
│
├── INTEGRATION_GUIDE.md         # This file
├── AUDIT_IMPLEMENTATION_SUMMARY.md
├── requirements.txt
└── README.md
```

---

## 🚀 How Everything Works Together

### Phase 1: Client Prepares Secure Message

**File:** `client/client.py`

```python
# 1. Generate random AES-256 key
aes_key = generate_aes_key()

# 2. Create JSON payload
payload = {"user_id": "12345", "action": "transfer"}

# 3. Encrypt payload
ciphertext, nonce = encrypt_json_payload(json.dumps(payload), aes_key)

# 4. Generate RSA-2048 key pair
private_key_pem, public_key_pem = generate_rsa_key_pair()

# 5. Sign combined (ciphertext + nonce)
signed_data = (ciphertext + nonce).encode('utf-8')
signature = sign_data(signed_data, private_key_pem)

# 6. Create secure message
secure_message = {
    "ciphertext": ciphertext,
    "nonce": nonce,
    "signature": signature,
    "public_key": public_key_pem.decode('utf-8')
}
```

**Output:** Secure message ready for transmission

---

### Phase 2: Client Sends to Server

**Option A: Direct HTTP to Main Server**

```bash
curl -X POST http://localhost:5000/receive-data \
  -H "Content-Type: application/json" \
  -d '{
    "ciphertext": "base64_data",
    "nonce": "base64_nonce",
    "signature": "base64_sig",
    "public_key": "PEM_KEY"
  }'
```

**Option B: Via Dashboard Form**

1. Navigate to `http://localhost:5001`
2. Enter data in "Send Encrypted Data" form
3. Click "Send Secure Data"
4. System encrypts and prepares message

---

### Phase 3: Server Validates & Audits

**File:** `server/app.py` → `/receive-data` endpoint

```
Incoming Request
      ↓
security_check() [server/security.py]
      ├─ Validate JSON format
      ├─ Check all required fields present
      │
      └─ audit_secure_message() [server/audit.py]
         ├─ Extract components
         ├─ Compute SHA-256 payload hash
         ├─ Verify RSA signature
         │
         └─ log_event()
            └─ Write to SQLite database
               ├─ Status: ACCEPTED or REJECTED
               ├─ Reason: Why decision made
               ├─ Timestamp: UTC ISO
               └─ Hash: Tamper fingerprint

Response Sent to Client
```

---

### Phase 4: Dashboard Displays Audit Trail

**File:** `SecureSync/dashboard/app.py` & `templates/index.html`

**Dashboard Endpoints:**

- `GET /` - Main dashboard
  - Displays live audit logs from database
  - Shows statistics (total, accepted, rejected)
  - Displays acceptance rate

- `GET /api/logs?limit=20` - Audit logs as JSON
  - Query audit database
  - Return formatted logs

- `GET /api/audit` - Statistics endpoint
  - Return summary statistics

- `POST /send-data` - Create encrypted message
  - Encrypts form input
  - Returns secure message object

**Dashboard Features:**
- ✅ Real-time audit log display
- ✅ Live statistics (auto-refresh every 5 seconds)
- ✅ Send encrypted data form
- ✅ Mobile-responsive design
- ✅ Color-coded status (Green=ACCEPTED, Red=REJECTED)

---

## 💻 Running the Complete System

### Step 1: Install Dependencies

```bash
cd c:\Users\prath\OneDrive\Desktop\HACKATHON\SecureSync
pip install -r requirements.txt
```

**Required packages:**
- cryptography==42.0.5
- Flask (latest)
- python-dotenv==1.0.0

### Step 2: Start Main Server (Terminal 1)

```bash
cd c:\Users\prath\OneDrive\Desktop\HACKATHON\SecureSync
python server/app.py
```

**Output:**
```
[INFO] Starting SecureSync Flask server...
 * Running on http://localhost:5000
 * Debug mode: on
```

### Step 3: Start Dashboard (Terminal 2)

```bash
cd c:\Users\prath\OneDrive\Desktop\HACKATHON\SecureSync
python SecureSync/dashboard/app.py
```

**Output:**
```
[INFO] Starting SecureSync Dashboard on http://localhost:5001
[INFO] Main Server running on http://localhost:5000
 * Running on http://localhost:5001
 * Debug mode: on
```

### Step 4: Send Test Data (Terminal 3 - Option A)

**Option A: Run Python Client**

```bash
cd c:\Users\prath\OneDrive\Desktop\HACKATHON\SecureSync
python client/client.py
```

**Option B: Use Dashboard Form**

1. Open browser: `http://localhost:5001`
2. Enter text in form: "Test message"
3. Click "Send Secure Data"
4. View results in dashboard

**Option C: Use curl**

```bash
# Create test data and send to server
curl -X POST http://localhost:5000/receive-data \
  -H "Content-Type: application/json" \
  -d '{
    "ciphertext": "your_base64_ciphertext",
    "nonce": "your_base64_nonce",
    "signature": "your_base64_signature",
    "public_key": "-----BEGIN PUBLIC KEY-----\n..."
  }'
```

---

## 📊 Live Audit Logs in Action

### Dashboard Display (http://localhost:5001)

```
🔐 SecureSync – Audit Logs

Total Requests: 5
Accepted: 3 | Rejected: 2
Acceptance Rate: 60.0%

┌─────────────────────────────────────────────────────┐
│ Log ID │ Timestamp            │ Status    │ Reason   │
├─────────────────────────────────────────────────────┤
│   5    │ 2026-01-24T16:15:32  │ ACCEPTED  │ Sig OK   │
│   4    │ 2026-01-24T16:15:28  │ REJECTED  │ Sig Bad  │
│   3    │ 2026-01-24T16:15:24  │ ACCEPTED  │ Sig OK   │
│   2    │ 2026-01-24T16:15:20  │ REJECTED  │ Sig Bad  │
│   1    │ 2026-01-24T16:15:16  │ ACCEPTED  │ Sig OK   │
└─────────────────────────────────────────────────────┘
```

---

## 🔐 Security Flow Example

### Valid Message Flow

```
Client:
1. Payload: {"user": "alice", "action": "transfer"}
2. Encrypt with AES-256-GCM
   Ciphertext: k8jFx2mP9qL...
   Nonce: jK2Fh9mX...

3. Sign with RSA-2048:
   SignData = Ciphertext + Nonce
   Signature: eYjFk9mP2qL...

Server Receives:
1. security_check()
   ✓ Valid JSON
   ✓ All fields present

2. audit_secure_message()
   • Hash = SHA256(Ciphertext + Nonce)
   • Verify Signature with PublicKey
   ✓ Signature Valid
   
3. log_event()
   INSERT audit_log:
   - ID: 1
   - timestamp: 2026-01-24T16:15:16.123+00:00
   - payload_hash: 7a4f8c9e...
   - status: ACCEPTED
   - reason: Signature verification passed

Dashboard:
✓ [1] 2026-01-24T16:15:16 - ACCEPTED - Signature verification passed
```

### Tampered Message Flow

```
Attacker:
1. Original Signature was: abc123...
2. Change Ciphertext: k8jFx2mP9qL... → k8jFx2mP9qM...
3. Keep old Signature: abc123... (doesn't match changed data!)

Server Receives:
1. security_check()
   ✓ Valid JSON
   ✓ All fields present

2. audit_secure_message()
   • Hash = SHA256(k8jFx2mP9qM... + jK2Fh9mX...)  [NEW HASH]
   • Verify Signature with PublicKey
   ✗ Signature INVALID (doesn't match new data)
   
3. log_event()
   INSERT audit_log:
   - ID: 2
   - timestamp: 2026-01-24T16:15:20.456+00:00
   - payload_hash: different_hash...
   - status: REJECTED
   - reason: Signature verification failed

Dashboard:
✗ [2] 2026-01-24T16:15:20 - REJECTED - Signature verification failed
```

---

## 🧪 Testing the Integration

### Test 1: Valid Message

```bash
# Use dashboard form or client.py
Result: ✓ ACCEPTED in audit logs
```

### Test 2: Tamper Detection

```bash
# Modify ciphertext manually in curl request
Result: ✗ REJECTED in audit logs - Signature mismatch
```

### Test 3: Missing Fields

```bash
# Send JSON without "signature" field
Result: ✗ 400 Bad Request - Missing required fields
```

### Test 4: Invalid JSON

```bash
# Send plain text instead of JSON
Result: ✗ 400 Bad Request - Request must be JSON
```

### Test 5: Wrong Key

```bash
# Use different AES key for decryption
Result: ✓ ACCEPTED (signature valid) but data decrypts to garbage
```

---

## 📈 Monitoring & Maintenance

### View Audit Logs via API

```bash
# Get last 10 logs
curl http://localhost:5001/api/logs?limit=10

# Response:
{
  "status": "success",
  "count": 10,
  "logs": [
    {
      "id": 10,
      "timestamp": "2026-01-24T16:20:00.123+00:00",
      "payload_hash": "7a4f8c9e...",
      "status": "ACCEPTED",
      "reason": "Signature verification passed"
    },
    ...
  ]
}
```

### Get Statistics

```bash
# Get stats
curl http://localhost:5001/api/stats

# Response:
{
  "status": "success",
  "stats": {
    "total": 15,
    "accepted": 12,
    "rejected": 3,
    "acceptance_rate": "80.0%"
  }
}
```

### Database Queries

```bash
# View all audit records
sqlite3 server/database.db "SELECT * FROM audit_log;"

# Count by status
sqlite3 server/database.db "SELECT status, COUNT(*) FROM audit_log GROUP BY status;"

# Get last 5 records
sqlite3 server/database.db "SELECT id, timestamp, status FROM audit_log ORDER BY id DESC LIMIT 5;"
```

---

## 🐛 Troubleshooting

### Port 5000/5001 Already in Use

```bash
# Kill existing process
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Or use different ports in code
```

### Database Lock Error

```
sqlite3.OperationalError: database is locked
```

**Solution:** Ensure only one app writes to database. Multiple readers OK.

### Import Errors

```bash
# Ensure all paths are correct
export PYTHONPATH=%PYTHONPATH%;c:\Users\prath\OneDrive\Desktop\HACKATHON\SecureSync
```

### Signature Verification Fails

- Check public_key is correctly formatted
- Verify signature was computed on same data
- Check RSA key pair is valid

---

## 📝 Files Modified/Created in This Integration

### New Files
- ✅ `INTEGRATION_GUIDE.md` - This file
- ✅ `SecureSync/dashboard/app.py` - Updated with full API
- ✅ `SecureSync/dashboard/templates/index.html` - Updated with dynamic content

### Modified Files
- ✅ `server/app.py` - Enhanced endpoints and error handling
- ✅ `server/security.py` - Created with validation logic

### Existing Files (Unchanged)
- `client/client.py`
- `client/crypto_utils.py`
- `server/audit.py`
- `server/test_audit.py`
- `server/database.db`

---

## ✅ Verification Checklist

- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] Main server running on port 5000
- [ ] Dashboard running on port 5001
- [ ] Database created and populated
- [ ] Audit logs displaying in dashboard
- [ ] Form submission works
- [ ] Statistics updating correctly
- [ ] Tamper detection working (REJECTED for invalid signatures)

---

## 🎯 Summary

The SecureSync system is now fully integrated with:

1. **Client Layer** - Encrypts data with AES-256-GCM and signs with RSA-2048
2. **Server Layer** - Validates, verifies signatures, and audits all messages
3. **Audit Layer** - Persists non-repudiation trail in SQLite
4. **Dashboard Layer** - Displays real-time audit logs and statistics
5. **Integration** - All components work seamlessly together

**Result:** Complete end-to-end secure communication with non-repudiation audit trail! 🔐
