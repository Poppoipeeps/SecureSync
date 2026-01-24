"""
SecureSync Server - Secure Data Exchange Platform

Main Flask application combining:
- Data reception and validation
- Signature verification and audit logging
- Dashboard with real-time audit logs
- IP whitelist management

Endpoints:
- GET  / - Audit dashboard with statistics
- POST /receive-data - Receive and verify encrypted messages
- GET  /api/logs - Audit logs (JSON)
- GET  /api/stats - Statistics (JSON)
- GET  /api/whitelist - Whitelisted IPs
- POST /api/whitelist - Add IP to whitelist
- DELETE /api/whitelist/<id> - Remove IP from whitelist
"""

from flask import Flask, render_template, jsonify, request
from pathlib import Path
import sqlite3
import sys
import json
from datetime import datetime, timezone

# Add parent directory for imports
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from client.crypto_utils import verify_signature
from server.audit import (
    compute_payload_hash,
    log_event,
    get_audit_summary,
    view_audit_logs,
    _initialize_database
)

# Initialize Flask with templates at server/templates
app = Flask(__name__, template_folder=str(Path(__file__).parent / 'templates'))

# Database path
DB_PATH = str(Path(__file__).parent / 'database.db')


def get_db_connection():
    """Create database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _initialize_whitelist_table():
    """Initialize IP whitelist table."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ip_whitelist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip_address TEXT UNIQUE NOT NULL,
                description TEXT,
                added_at TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()
    except sqlite3.Error as e:
        print(f"[ERROR] Whitelist table init failed: {str(e)}")


def get_whitelisted_ips():
    """Get all whitelisted IP addresses."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, ip_address, description, added_at FROM ip_whitelist ORDER BY added_at DESC")
        ips = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return ips
    except Exception as e:
        print(f"[ERROR] Failed to get whitelisted IPs: {str(e)}")
        return []


def add_whitelisted_ip(ip_address, description=''):
    """Add IP to whitelist."""
    try:
        import re
        if not re.match(r'^(\d{1,3}\.){3}\d{1,3}$', ip_address):
            return False, "Invalid IP address format"
        
        conn = get_db_connection()
        cursor = conn.cursor()
        timestamp = datetime.now(timezone.utc).isoformat()
        
        cursor.execute(
            "INSERT INTO ip_whitelist (ip_address, description, added_at) VALUES (?, ?, ?)",
            (ip_address, description, timestamp)
        )
        conn.commit()
        conn.close()
        return True, f"IP {ip_address} added successfully"
    except sqlite3.IntegrityError:
        return False, f"IP {ip_address} is already whitelisted"
    except Exception as e:
        return False, str(e)


def remove_whitelisted_ip(ip_id):
    """Remove IP from whitelist."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT ip_address FROM ip_whitelist WHERE id = ?", (ip_id,))
        row = cursor.fetchone()
        
        if not row:
            return False, "IP entry not found"
        
        ip_address = row['ip_address']
        cursor.execute("DELETE FROM ip_whitelist WHERE id = ?", (ip_id,))
        conn.commit()
        conn.close()
        return True, f"IP {ip_address} removed successfully"
    except Exception as e:
        return False, str(e)


@app.route('/')
def dashboard():
    """Render audit dashboard with live data."""
    try:
        logs = view_audit_logs(20)
        stats = get_audit_summary()
        whitelisted_ips = get_whitelisted_ips()
        
        # Format logs for template
        formatted_logs = []
        for log in logs:
            formatted_logs.append({
                'id': log['id'],
                'timestamp': log['timestamp'][:19] if log['timestamp'] else 'N/A',
                'payload_hash': (log['payload_hash'][:16] + '...') if len(log['payload_hash']) > 16 else log['payload_hash'],
                'status': log['status'],
                'reason': log['reason']
            })
        
        return render_template('audit.html', logs=formatted_logs, stats=stats, whitelisted_ips=whitelisted_ips)
    except Exception as e:
        print(f"[ERROR] Dashboard error: {str(e)}")
        return render_template('audit.html', logs=[], 
                             stats={'total': 0, 'accepted': 0, 'rejected': 0, 'acceptance_rate': '0%'},
                             whitelisted_ips=[])


@app.route('/receive-data', methods=['POST'])
def receive_data():
    """Receive and verify secure messages."""
    try:
        if not request.is_json:
            return jsonify({"error": "Request must be JSON"}), 400
        
        secure_message = request.get_json()
        
        if not secure_message:
            return jsonify({"error": "No data received"}), 400
        
        # Validate required fields
        required_fields = {'ciphertext', 'nonce', 'signature', 'public_key'}
        missing_fields = required_fields - set(secure_message.keys())
        
        if missing_fields:
            return jsonify({
                "error": "Missing required fields",
                "missing": list(missing_fields)
            }), 400
        
        # Extract components
        ciphertext = secure_message["ciphertext"]
        nonce = secure_message["nonce"]
        signature = secure_message["signature"]
        public_key_pem = secure_message["public_key"]
        
        # Compute payload hash
        payload_hash = compute_payload_hash(ciphertext, nonce)
        
        # Verify signature
        signed_data = (ciphertext + nonce).encode('utf-8')
        public_key_bytes = public_key_pem.encode('utf-8') if isinstance(public_key_pem, str) else public_key_pem
        
        signature_valid = verify_signature(signed_data, signature, public_key_bytes)
        
        # Log result
        if signature_valid:
            log_event(payload_hash, "ACCEPTED", "Signature verification passed")
            print(f"[OK] Message verified and logged")
            return jsonify({
                "status": "received",
                "message": "Message verified and received",
                "verification": "passed"
            }), 200
        else:
            log_event(payload_hash, "REJECTED", "Signature verification failed")
            print(f"[WARN] Message verification failed")
            return jsonify({
                "error": "Signature verification failed",
                "status": "REJECTED"
            }), 401
            
    except Exception as e:
        print(f"[ERROR] Error processing message: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/logs')
def api_logs():
    """Get audit logs as JSON."""
    try:
        limit = request.args.get('limit', 20, type=int)
        logs = view_audit_logs(limit)
        return jsonify({'status': 'success', 'count': len(logs), 'logs': logs}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/stats')
def api_stats():
    """Get audit statistics as JSON."""
    try:
        stats = get_audit_summary()
        return jsonify({'status': 'success', 'stats': stats}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/whitelist', methods=['GET'])
def api_get_whitelist():
    """Get whitelisted IPs as JSON."""
    try:
        ips = get_whitelisted_ips()
        return jsonify({'status': 'success', 'count': len(ips), 'ips': ips}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/whitelist', methods=['POST'])
def api_add_whitelist():
    """Add IP to whitelist."""
    try:
        data = request.get_json()
        if not data or 'ip_address' not in data:
            return jsonify({'status': 'error', 'message': 'Missing ip_address field'}), 400
        
        ip_address = data['ip_address'].strip()
        description = data.get('description', '').strip()
        
        success, message = add_whitelisted_ip(ip_address, description)
        status_code = 200 if success else 400
        return jsonify({'status': 'success' if success else 'error', 'message': message}), status_code
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/whitelist/<int:ip_id>', methods=['DELETE'])
def api_remove_whitelist(ip_id):
    """Remove IP from whitelist."""
    try:
        success, message = remove_whitelisted_ip(ip_id)
        status_code = 200 if success else 400
        return jsonify({'status': 'success' if success else 'error', 'message': message}), status_code
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({'error': 'Internal server error', 'message': str(error)}), 500


if __name__ == '__main__':
    print("[INFO] ========================================")
    print("[INFO] SecureSync - Secure Data Exchange")
    print("[INFO] ========================================")
    print(f"[INFO] Database: {DB_PATH}")
    print("[INFO] Dashboard: http://localhost:5000")
    print("[INFO] ========================================")
    
    # Initialize databases
    _initialize_database()
    _initialize_whitelist_table()
    
    app.run(debug=True, host='localhost', port=5000)
