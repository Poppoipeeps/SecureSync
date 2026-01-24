"""
SecureSync Dashboard - Real-time Audit Log Monitoring

Endpoints:
- GET / - Audit logs dashboard
- GET /api/logs - Get audit logs as JSON
- GET /api/stats - Get audit statistics
- POST /send-data - Send encrypted data to server
"""

from flask import Flask, render_template, jsonify, request
from pathlib import Path
import sqlite3
import sys
import json

# Add parent paths for imports
parent_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(parent_dir))

from client.crypto_utils import (
    generate_aes_key,
    encrypt_json_payload,
    generate_rsa_key_pair,
    sign_data
)

app = Flask(__name__, template_folder='templates')

# Path to audit database
DB_PATH = str(parent_dir / "server" / "database.db")


def get_db_connection():
    """Get SQLite database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_audit_logs(limit=20):
    """
    Retrieve audit logs from database.
    
    Args:
        limit (int): Maximum number of logs to retrieve
        
    Returns:
        list: List of audit log dictionaries
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Query audit logs
        cursor.execute("""
            SELECT id, timestamp, payload_hash, status, reason
            FROM audit_log
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))
        
        logs = []
        for row in cursor.fetchall():
            timestamp_str = row['timestamp'][:19] if row['timestamp'] else 'N/A'  # Truncate timestamp for display
            hash_str = row['payload_hash'][:16] + '...' if len(row['payload_hash']) > 16 else row['payload_hash']
            
            logs.append({
                'id': row['id'],
                'timestamp': timestamp_str,
                'payload_hash': hash_str,
                'status': row['status'],
                'reason': row['reason']
            })
        
        conn.close()
        print(f"[DEBUG] Retrieved {len(logs)} logs from database")
        return logs
        
    except Exception as e:
        print(f"[ERROR] Failed to get audit logs: {str(e)}")
        import traceback
        traceback.print_exc()
        return []


def get_audit_stats():
    """
    Get audit statistics.
    
    Returns:
        dict: Statistics including total, accepted, and rejected counts
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Total logs
        cursor.execute("SELECT COUNT(*) as count FROM audit_log")
        total = cursor.fetchone()['count']
        
        # Accepted count
        cursor.execute("SELECT COUNT(*) as count FROM audit_log WHERE status = 'ACCEPTED'")
        accepted = cursor.fetchone()['count']
        
        # Rejected count
        cursor.execute("SELECT COUNT(*) as count FROM audit_log WHERE status = 'REJECTED'")
        rejected = cursor.fetchone()['count']
        
        conn.close()
        
        acceptance_rate = (accepted / total * 100) if total > 0 else 0
        
        return {
            'total': total,
            'accepted': accepted,
            'rejected': rejected,
            'acceptance_rate': f"{acceptance_rate:.1f}%"
        }
        
    except Exception as e:
        print(f"[ERROR] Failed to get stats: {str(e)}")
        return {'total': 0, 'accepted': 0, 'rejected': 0, 'acceptance_rate': '0%'}


@app.route('/')
def dashboard():
    """
    Main dashboard page.
    """
    try:
        logs = get_audit_logs(20)
        stats = get_audit_stats()
        
        print(f"[DEBUG] Rendering dashboard with {len(logs)} logs and stats: {stats}")
        
        return render_template('index.html', logs=logs, stats=stats)
    
    except Exception as e:
        print(f"[ERROR] Dashboard route failed: {str(e)}")
        import traceback
        traceback.print_exc()
        # Return with empty data on error
        return render_template('index.html', logs=[], stats={'total': 0, 'accepted': 0, 'rejected': 0, 'acceptance_rate': '0%'})


@app.route('/api/logs')
def api_get_logs():
    """
    API endpoint to get audit logs as JSON.
    
    Query params:
        limit (int): Maximum number of logs to return (default: 20)
    """
    limit = request.args.get('limit', 20, type=int)
    logs = get_audit_logs(limit)
    
    return jsonify({
        'status': 'success',
        'count': len(logs),
        'logs': logs
    }), 200


@app.route('/api/stats')
def api_get_stats():
    """
    API endpoint to get audit statistics.
    """
    stats = get_audit_stats()
    
    return jsonify({
        'status': 'success',
        'stats': stats
    }), 200


@app.route('/send-data', methods=['POST'])
def send_secure_data():
    """
    Send encrypted data to the SecureSync server.
    
    Expected payload:
    {
        "data": "Any data to encrypt"
    }
    
    Returns:
        JSON response with status and server response
    """
    try:
        request_data = request.get_json()
        
        if not request_data or 'data' not in request_data:
            return jsonify({
                'status': 'error',
                'message': 'Missing "data" field'
            }), 400
        
        # Get data to encrypt
        payload = {'message': request_data['data']}
        payload_json = json.dumps(payload)
        
        # Generate encryption and signing keys
        aes_key = generate_aes_key()
        private_key_pem, public_key_pem = generate_rsa_key_pair()
        
        # Encrypt payload
        ciphertext, nonce = encrypt_json_payload(payload_json, aes_key)
        
        # Sign combined data
        signed_data = (ciphertext + nonce).encode('utf-8')
        signature = sign_data(signed_data, private_key_pem)
        
        # Create secure message
        secure_message = {
            'ciphertext': ciphertext,
            'nonce': nonce,
            'signature': signature,
            'public_key': public_key_pem.decode('utf-8') if isinstance(public_key_pem, bytes) else public_key_pem
        }
        
        # Note: In production, send this to server/app.py at http://localhost:5000/receive-data
        print(f"[INFO] Secure message ready for transmission")
        print(f"[INFO] Ciphertext: {ciphertext[:80]}...")
        
        return jsonify({
            'status': 'success',
            'message': 'Data encrypted and ready to send',
            'secure_message': secure_message
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to encrypt data: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


if __name__ == "__main__":
    print("[INFO] Starting SecureSync Dashboard on http://localhost:5001")
    print("[INFO] Main Server running on http://localhost:5000")
    app.run(port=5001, debug=True)
