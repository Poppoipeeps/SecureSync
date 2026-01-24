"""
SecureSync Audit Dashboard

Displays real-time audit logs from the SQLite database with Jinja2 templating.

Routes:
- GET / - Main audit dashboard (renders audit.html with live data)
- GET /api/logs - Get logs as JSON
- GET /api/stats - Get statistics as JSON
- POST /send-data - Encrypt and send data to main server
"""

from flask import Flask, render_template, jsonify, request
from pathlib import Path
import sqlite3
import sys
import json

# Add parent directory to path for imports
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from client.crypto_utils import (
    generate_aes_key,
    encrypt_json_payload,
    generate_rsa_key_pair,
    sign_data
)

# Initialize Flask app with templates folder in server directory
app = Flask(__name__, template_folder=str(Path(__file__).parent / 'templates'))

# Database path
DB_PATH = str(Path(__file__).parent / 'database.db')


def get_db_connection():
    """
    Create a database connection with row factory.
    
    Returns:
        sqlite3.Connection: Database connection
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _initialize_whitelist_table():
    """
    Initialize IP whitelist table if it doesn't exist.
    """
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
        print("[DEBUG] IP whitelist table initialized")
    except sqlite3.Error as e:
        print(f"[ERROR] Failed to initialize whitelist table: {str(e)}")


def get_whitelisted_ips():
    """
    Get all whitelisted IP addresses.
    
    Returns:
        list: List of whitelisted IP dictionaries
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, ip_address, description, added_at FROM ip_whitelist ORDER BY added_at DESC")
        
        ips = []
        for row in cursor.fetchall():
            ips.append({
                'id': row['id'],
                'ip_address': row['ip_address'],
                'description': row['description'] or 'No description',
                'added_at': row['added_at'][:10]  # Date only
            })
        
        conn.close()
        return ips
        
    except Exception as e:
        print(f"[ERROR] Failed to get whitelisted IPs: {str(e)}")
        return []


def add_whitelisted_ip(ip_address, description=''):
    """
    Add an IP address to the whitelist.
    
    Args:
        ip_address (str): IP address to whitelist
        description (str): Optional description
        
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        # Validate IP format
        import re
        ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        if not re.match(ip_pattern, ip_address):
            return False, "Invalid IP address format"
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        timestamp = __import__('datetime').datetime.utcnow().isoformat()
        
        cursor.execute("""
            INSERT INTO ip_whitelist (ip_address, description, added_at)
            VALUES (?, ?, ?)
        """, (ip_address, description, timestamp))
        
        conn.commit()
        conn.close()
        
        print(f"[OK] IP {ip_address} added to whitelist")
        return True, f"IP {ip_address} added successfully"
        
    except sqlite3.IntegrityError:
        return False, f"IP {ip_address} is already whitelisted"
    except Exception as e:
        print(f"[ERROR] Failed to add IP: {str(e)}")
        return False, str(e)


def remove_whitelisted_ip(ip_id):
    """
    Remove an IP address from the whitelist.
    
    Args:
        ip_id (int): ID of whitelist entry to remove
        
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get IP before deleting
        cursor.execute("SELECT ip_address FROM ip_whitelist WHERE id = ?", (ip_id,))
        row = cursor.fetchone()
        
        if not row:
            return False, "Whitelist entry not found"
        
        ip_address = row['ip_address']
        
        # Delete the entry
        cursor.execute("DELETE FROM ip_whitelist WHERE id = ?", (ip_id,))
        
        conn.commit()
        conn.close()
        
        print(f"[OK] IP {ip_address} removed from whitelist")
        return True, f"IP {ip_address} removed successfully"
        
    except Exception as e:
        print(f"[ERROR] Failed to remove IP: {str(e)}")
        return False, str(e)


def get_audit_logs(limit=20):
    """
    Fetch audit logs from SQLite database.
    
    Args:
        limit (int): Maximum number of logs to retrieve
        
    Returns:
        list: List of log dictionaries with id, timestamp, payload_hash, status, reason
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Query audit logs in reverse chronological order
        cursor.execute("""
            SELECT id, timestamp, payload_hash, status, reason
            FROM audit_log
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        
        logs = []
        for row in cursor.fetchall():
            timestamp = row['timestamp']
            # Format timestamp for display (remove microseconds)
            if timestamp:
                timestamp = timestamp[:19]  # Keep only YYYY-MM-DDTHH:MM:SS
            
            # Truncate hash for display
            payload_hash = row['payload_hash']
            if len(payload_hash) > 20:
                payload_hash = payload_hash[:20] + '...'
            
            logs.append({
                'id': row['id'],
                'timestamp': timestamp,
                'payload_hash': payload_hash,
                'status': row['status'],
                'reason': row['reason']
            })
        
        conn.close()
        print(f"[DEBUG] Fetched {len(logs)} audit logs from database")
        return logs
        
    except sqlite3.Error as e:
        print(f"[ERROR] Database error in get_audit_logs: {str(e)}")
        import traceback
        traceback.print_exc()
        return []
    except Exception as e:
        print(f"[ERROR] Unexpected error in get_audit_logs: {str(e)}")
        import traceback
        traceback.print_exc()
        return []


def get_audit_stats():
    """
    Compute audit statistics from database.
    
    Returns:
        dict: Statistics with total, accepted, rejected, and acceptance_rate
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get total count
        cursor.execute("SELECT COUNT(*) as count FROM audit_log")
        total = cursor.fetchone()['count']
        
        # Get accepted count
        cursor.execute("SELECT COUNT(*) as count FROM audit_log WHERE status = 'ACCEPTED'")
        accepted = cursor.fetchone()['count']
        
        # Get rejected count
        cursor.execute("SELECT COUNT(*) as count FROM audit_log WHERE status = 'REJECTED'")
        rejected = cursor.fetchone()['count']
        
        conn.close()
        
        # Calculate acceptance rate
        if total > 0:
            acceptance_rate = (accepted / total) * 100
            rate_str = f"{acceptance_rate:.1f}%"
        else:
            rate_str = "0.0%"
        
        stats = {
            'total': total,
            'accepted': accepted,
            'rejected': rejected,
            'acceptance_rate': rate_str
        }
        
        print(f"[DEBUG] Computed stats: {stats}")
        return stats
        
    except sqlite3.Error as e:
        print(f"[ERROR] Database error in get_audit_stats: {str(e)}")
        return {'total': 0, 'accepted': 0, 'rejected': 0, 'acceptance_rate': '0.0%'}
    except Exception as e:
        print(f"[ERROR] Unexpected error in get_audit_stats: {str(e)}")
        return {'total': 0, 'accepted': 0, 'rejected': 0, 'acceptance_rate': '0.0%'}


@app.route('/')
def audit_dashboard():
    """
    Main audit dashboard page.
    
    Renders audit.html with:
    - logs: list of recent audit log entries from database
    - stats: dictionary with audit statistics
    - whitelisted_ips: list of whitelisted IPs
    """
    try:
        print("[INFO] Loading audit dashboard...")
        
        # Fetch data from database
        logs = get_audit_logs(20)
        stats = get_audit_stats()
        whitelisted_ips = get_whitelisted_ips()
        
        print(f"[DEBUG] Passing to template: {len(logs)} logs, stats={stats}, {len(whitelisted_ips)} IPs")
        
        # Render template with data
        return render_template('audit.html', logs=logs, stats=stats, whitelisted_ips=whitelisted_ips)
        
    except Exception as e:
        print(f"[ERROR] Error loading dashboard: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Return with empty data on error
        return render_template('audit.html', 
                             logs=[], 
                             stats={'total': 0, 'accepted': 0, 'rejected': 0, 'acceptance_rate': '0%'},
                             whitelisted_ips=[])


@app.route('/api/logs')
def api_logs():
    """
    API endpoint: Get audit logs as JSON.
    
    Query parameters:
        limit (int): Maximum number of logs (default: 20)
    
    Returns:
        JSON: {status: 'success', count: N, logs: [...]}
    """
    try:
        limit = request.args.get('limit', 20, type=int)
        logs = get_audit_logs(limit)
        
        return jsonify({
            'status': 'success',
            'count': len(logs),
            'logs': logs
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/stats')
def api_stats():
    """
    API endpoint: Get audit statistics as JSON.
    
    Returns:
        JSON: {status: 'success', stats: {...}}
    """
    try:
        stats = get_audit_stats()
        
        return jsonify({
            'status': 'success',
            'stats': stats
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/whitelist', methods=['GET'])
def api_get_whitelist():
    """
    API endpoint: Get whitelisted IPs as JSON.
    
    Returns:
        JSON: {status: 'success', ips: [...]}
    """
    try:
        ips = get_whitelisted_ips()
        
        return jsonify({
            'status': 'success',
            'count': len(ips),
            'ips': ips
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/whitelist', methods=['POST'])
def api_add_whitelist():
    """
    API endpoint: Add IP to whitelist.
    
    Request body:
        {
            "ip_address": "192.168.1.100",
            "description": "Office network"
        }
    
    Returns:
        JSON: {status: 'success' or 'error', message: '...'}
    """
    try:
        data = request.get_json()
        
        if not data or 'ip_address' not in data:
            return jsonify({
                'status': 'error',
                'message': 'Missing ip_address field'
            }), 400
        
        ip_address = data['ip_address'].strip()
        description = data.get('description', '').strip()
        
        success, message = add_whitelisted_ip(ip_address, description)
        
        status_code = 200 if success else 400
        return jsonify({
            'status': 'success' if success else 'error',
            'message': message
        }), status_code
        
    except Exception as e:
        print(f"[ERROR] Error adding IP to whitelist: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/whitelist/<int:ip_id>', methods=['DELETE'])
def api_remove_whitelist(ip_id):
    """
    API endpoint: Remove IP from whitelist.
    
    URL parameter:
        ip_id: ID of whitelist entry to remove
    
    Returns:
        JSON: {status: 'success' or 'error', message: '...'}
    """
    try:
        success, message = remove_whitelisted_ip(ip_id)
        
        status_code = 200 if success else 400
        return jsonify({
            'status': 'success' if success else 'error',
            'message': message
        }), status_code
        
    except Exception as e:
        print(f"[ERROR] Error removing IP from whitelist: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/send-data', methods=['POST'])
def send_secure_data():
    """
    Encrypt data and prepare for sending to main server.
    
    Expected request body:
        {
            "data": "string to encrypt"
        }
    
    Returns:
        JSON: {status: 'success', message: '...', secure_message: {...}}
    """
    try:
        request_data = request.get_json()
        
        if not request_data or 'data' not in request_data:
            return jsonify({
                'status': 'error',
                'message': 'Missing "data" field in request'
            }), 400
        
        data_to_send = request_data['data'].strip()
        
        if not data_to_send:
            return jsonify({
                'status': 'error',
                'message': 'Data field cannot be empty'
            }), 400
        
        print(f"[INFO] Encrypting data: {data_to_send[:50]}...")
        
        # Create payload
        payload = {
            'message': data_to_send,
            'timestamp': __import__('datetime').datetime.utcnow().isoformat()
        }
        payload_json = json.dumps(payload)
        
        # Generate keys
        aes_key = generate_aes_key()
        private_key_pem, public_key_pem = generate_rsa_key_pair()
        
        # Encrypt with AES-256-GCM
        ciphertext, nonce = encrypt_json_payload(payload_json, aes_key)
        
        # Sign with RSA-2048
        signed_data = (ciphertext + nonce).encode('utf-8')
        signature = sign_data(signed_data, private_key_pem)
        
        # Create secure message
        secure_message = {
            'ciphertext': ciphertext,
            'nonce': nonce,
            'signature': signature,
            'public_key': public_key_pem.decode('utf-8') if isinstance(public_key_pem, bytes) else public_key_pem
        }
        
        print(f"[OK] Data encrypted successfully")
        print(f"[INFO] To send to server, POST this to http://localhost:5000/receive-data")
        
        return jsonify({
            'status': 'success',
            'message': 'Data encrypted and ready to send to secure server',
            'secure_message': secure_message
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to encrypt data: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        'error': 'Endpoint not found',
        'available_endpoints': [
            'GET / (audit dashboard)',
            'GET /api/logs (JSON logs)',
            'GET /api/stats (JSON stats)',
            'POST /send-data (encrypt and send)'
        ]
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    print(f"[ERROR] Server error: {str(error)}")
    return jsonify({
        'error': 'Internal server error',
        'message': str(error)
    }), 500


if __name__ == '__main__':
    print("[INFO] SecureSync Audit Dashboard")
    print("[INFO] Database: " + DB_PATH)
    print("[INFO] Starting on http://localhost:5002")
    print("[INFO] Main server: http://localhost:5000")
    print("[INFO] Open browser to http://localhost:5002")
    
    # Initialize whitelist table
    _initialize_whitelist_table()
    
    app.run(debug=True, host='localhost', port=5002)
