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
    """
    try:
        print("[INFO] Loading audit dashboard...")
        
        # Fetch data from database
        logs = get_audit_logs(20)
        stats = get_audit_stats()
        
        print(f"[DEBUG] Passing to template: {len(logs)} logs, stats={stats}")
        
        # Render template with data
        return render_template('audit.html', logs=logs, stats=stats)
        
    except Exception as e:
        print(f"[ERROR] Error loading dashboard: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Return with empty data on error
        return render_template('audit.html', 
                             logs=[], 
                             stats={'total': 0, 'accepted': 0, 'rejected': 0, 'acceptance_rate': '0%'})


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
    app.run(debug=True, host='localhost', port=5002)
