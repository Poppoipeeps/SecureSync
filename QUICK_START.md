# SecureSync - Quick Start Guide

Get SecureSync running in **2 minutes**.

## 1. Install Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install packages
pip install -r requirements.txt
```

## 2. Start Server

```bash
python server/app.py
```

Output:
```
[INFO] ========================================
[INFO] SecureSync - Secure Data Exchange
[INFO] ========================================
[INFO] Database: .../server/database.db
[INFO] Dashboard: http://localhost:5000
[INFO] ========================================
```

 Server running on **http://localhost:5000**

## 3. Send Test Message

In a **new terminal** (keep server running):

```bash
# Activate venv first (same as step 1)
venv\Scripts\activate

# Run client
python -m client.client
```

**Follow the prompts:**
- Generate keys (first time only)
- Send encrypted + signed message
- Watch dashboard update in real-time

## 4. Access Dashboard

Open your browser:
- **URL**: http://localhost:5000
- **View**: Real-time audit logs, statistics, IP whitelist

## Common Tasks

### View API Logs (JSON)
```bash
curl http://localhost:5000/api/logs?limit=10
```

### View Statistics
```bash
curl http://localhost:5000/api/stats
```

### Get Whitelisted IPs
```bash
curl http://localhost:5000/api/whitelist
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Port 5000 in use | Change port in `server/app.py` or: `netstat -ano \| findstr :5000` |
| Import error | Ensure venv activated: `venv\Scripts\activate` |
| Flask missing | `pip install flask==2.3.0` |
| Database locked | Restart server |

## File Structure

```
SecureSync/
 client/
    client.py
    crypto_utils.py
 server/
    app.py              (Main Flask app)
    audit.py            (Audit logging)
    database.db         (SQLite DB)
    templates/
        audit.html
 README.md               (Full docs)
```

---

**For complete documentation:** See [README.md](README.md)

**Questions?** Open an issue on [GitHub](https://github.com/Poppoipeeps/SecureSync)
