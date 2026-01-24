"""
Security validation module for Flask application.

Handles request validation, secure message verification, and audit logging
for all incoming data to the /receive-data endpoint.
"""

from flask import request, jsonify
from audit import audit_secure_message


def security_check():
    """
    Validate incoming request for secure message components.
    
    Performs the following checks:
    1. Validates request is JSON
    2. Checks all required fields present (ciphertext, nonce, signature, public_key)
    3. Verifies RSA digital signature via audit module
    4. Logs all attempts (accepted/rejected) to database
    
    Returns:
        - Flask response object with error if validation fails
        - None if validation passes (allow request to proceed)
        
    Example:
        @app.route('/receive-data', methods=['POST'])
        def receive_data():
            error = security_check()
            if error:
                return error  # Return error response
            
            # Proceed with processing safe data
            data = request.get_json()
    """
    
    try:
        # Step 1: Validate JSON content
        if not request.is_json:
            return jsonify({"error": "Request must be JSON"}), 400
        
        secure_message = request.get_json()
        
        if not secure_message:
            return jsonify({"error": "No data received"}), 400
        
        # Step 2: Validate required fields
        required_fields = {'ciphertext', 'nonce', 'signature', 'public_key'}
        missing_fields = required_fields - set(secure_message.keys())
        
        if missing_fields:
            return jsonify({
                "error": "Missing required fields",
                "missing": list(missing_fields)
            }), 400
        
        # Step 3: Verify message signature via audit module
        print("[INFO] Validating incoming secure message...")
        
        is_valid = audit_secure_message(secure_message)
        
        if not is_valid:
            print("[WARN] Security validation failed - signature verification failed")
            return jsonify({
                "error": "Security validation failed",
                "reason": "Signature verification failed",
                "status": "REJECTED"
            }), 401
        
        print("[OK] Security validation passed")
        return None  # Allow request to proceed
        
    except ValueError as e:
        print(f"[ERROR] Invalid data format: {str(e)}")
        return jsonify({
            "error": "Invalid data format",
            "details": str(e)
        }), 400
        
    except Exception as e:
        print(f"[ERROR] Security check failed: {str(e)}")
        return jsonify({
            "error": "Security check failed",
            "details": str(e)
        }), 500


def get_audit_info():
    """
    Get audit log summary for monitoring.
    
    Returns:
        dict: Summary of audit logs with acceptance/rejection statistics
    """
    try:
        from audit import get_audit_summary, view_audit_logs
        
        summary = get_audit_summary()
        recent_logs = view_audit_logs(limit=5)
        
        return {
            "summary": summary,
            "recent_logs": recent_logs
        }
    except Exception as e:
        print(f"[ERROR] Failed to get audit info: {str(e)}")
        return None
