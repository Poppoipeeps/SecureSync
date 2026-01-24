"""
SecureSync Flask Server

Endpoints:
- GET / - Health check
- POST /receive-data - Receive and verify secure messages with audit logging
- GET /audit - Get audit log summary (optional, for monitoring)
"""

from flask import Flask, jsonify, request
from security import security_check, get_audit_info

app = Flask(__name__)


@app.route('/')
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "ok", "message": "SecureSync server running"}), 200


@app.route('/receive-data', methods=['POST'])
def receive_data():
    """
    Receive and verify secure messages.
    
    Expected payload (JSON):
    {
        "ciphertext": "base64-encoded-ciphertext",
        "nonce": "base64-encoded-nonce",
        "signature": "base64-encoded-signature",
        "public_key": "PEM-encoded-public-key"
    }
    
    Returns:
    - 400: Missing required fields or invalid JSON
    - 401: Signature verification failed (tampered message)
    - 200: Message received and verified successfully
    """
    
    # Security validation with audit logging
    security_error = security_check()
    if security_error:
        return security_error
    
    # Message passed security validation
    data = request.get_json()
    
    print(f"[OK] Secure message received and verified")
    print(f"[INFO] Ciphertext (truncated): {data['ciphertext'][:80]}...")
    
    return jsonify({
        "status": "received",
        "message": "Secure message verified and received",
        "verification": "passed"
    }), 200


@app.route('/audit', methods=['GET'])
def audit_summary():
    """
    Get audit log summary and recent entries.
    
    Returns:
    - Audit summary (total, accepted, rejected counts)
    - Recent audit log entries
    """
    audit_info = get_audit_info()
    
    if audit_info is None:
        return jsonify({"error": "Failed to retrieve audit logs"}), 500
    
    return jsonify(audit_info), 200


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        "error": "Endpoint not found",
        "available_endpoints": [
            "GET /",
            "POST /receive-data",
            "GET /audit"
        ]
    }), 404


@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors."""
    return jsonify({"error": "Method not allowed"}), 405


if __name__ == "__main__":
    print("[INFO] Starting SecureSync Flask server...")
    app.run(debug=True, host='localhost', port=5000)
    