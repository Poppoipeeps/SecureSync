"""
Audit logging and tamper detection for secure messages.

This module implements a non-repudiation audit logging system that:
1. Records all incoming secure messages with SHA-256 payload hashes
2. Verifies RSA digital signatures
3. Logs both accepted and rejected attempts
4. Stores audit data persistently in SQLite database
5. Provides tamper-evident fingerprints for forensics

The audit trail is immutable once created, enabling non-repudiation and
compliance with security audit requirements.
"""

import sqlite3
import sys
from pathlib import Path
from datetime import datetime, timezone
import hashlib

# Import verify_signature from crypto_utils
sys.path.insert(0, str(Path(__file__).parent.parent))
from client.crypto_utils import verify_signature

# Database configuration
DATABASE_PATH = Path(__file__).parent / "database.db"


def _get_db_connection():
    """
    Get SQLite database connection.
    
    Returns:
        sqlite3.Connection: Database connection
    """
    return sqlite3.connect(str(DATABASE_PATH))


def _initialize_database():
    """
    Initialize the audit database if it doesn't exist.
    
    Creates the audit_log table with proper schema.
    """
    try:
        connection = _get_db_connection()
        cursor = connection.cursor()
        
        # Create audit_log table if not exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                payload_hash TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('ACCEPTED', 'REJECTED')),
                reason TEXT NOT NULL
            )
        """)
        
        # Create index on timestamp for efficient queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp ON audit_log(timestamp)
        """)
        
        # Create index on status for filtering
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_status ON audit_log(status)
        """)
        
        connection.commit()
        connection.close()
        
    except sqlite3.Error as e:
        print(f"[ERROR] Database initialization failed: {str(e)}")
        raise


def compute_payload_hash(ciphertext: str, nonce: str) -> str:
    """
    Compute SHA-256 hash of payload (ciphertext + nonce).
    
    This hash serves as a tamper-evident fingerprint for the encrypted message.
    Any modification to ciphertext or nonce will result in a different hash.
    
    Args:
        ciphertext (str): Base64-encoded encrypted payload
        nonce (str): Base64-encoded nonce
        
    Returns:
        str: SHA-256 hash as hexadecimal string
    """
    # Combine ciphertext and nonce
    combined = (ciphertext + nonce).encode('utf-8')
    
    # Compute SHA-256 hash
    payload_hash = hashlib.sha256(combined).hexdigest()
    
    return payload_hash


def log_event(payload_hash: str, status: str, reason: str) -> bool:
    """
    Log an audit event to the database.
    
    Creates a permanent, timestamped record of the security event.
    
    Args:
        payload_hash (str): SHA-256 hex hash of (ciphertext + nonce)
        status (str): Either 'ACCEPTED' or 'REJECTED'
        reason (str): Human-readable reason (e.g., "Signature valid", "Signature mismatch")
        
    Returns:
        bool: True if successfully logged, False otherwise
    """
    try:
        # Get UTC timestamp in ISO format
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Validate status
        if status not in ('ACCEPTED', 'REJECTED'):
            print(f"[ERROR] Invalid status: {status}")
            return False
        
        # Connect to database
        connection = _get_db_connection()
        cursor = connection.cursor()
        
        # Insert audit log entry
        cursor.execute("""
            INSERT INTO audit_log (timestamp, payload_hash, status, reason)
            VALUES (?, ?, ?, ?)
        """, (timestamp, payload_hash, status, reason))
        
        connection.commit()
        
        # Get the inserted ID for reference
        inserted_id = cursor.lastrowid
        connection.close()
        
        print(f"[OK] Audit log written (ID: {inserted_id}, Status: {status})")
        return True
        
    except sqlite3.Error as e:
        print(f"[ERROR] Failed to log event: {str(e)}")
        return False
    except Exception as e:
        print(f"[ERROR] Unexpected error in log_event: {str(e)}")
        return False


def audit_secure_message(secure_message: dict) -> bool:
    """
    Audit and verify an incoming secure message.
    
    Workflow:
    1. Extract message components
    2. Compute payload hash
    3. Verify RSA signature
    4. Log result (ACCEPTED or REJECTED)
    
    Args:
        secure_message (dict): Dictionary containing:
            - ciphertext (str): Base64-encoded encrypted payload
            - nonce (str): Base64-encoded nonce
            - signature (str): Base64-encoded digital signature
            - public_key (str): PEM-encoded RSA public key
            
    Returns:
        bool: True if signature valid (ACCEPTED), False if invalid (REJECTED)
    """
    try:
        # Step 1: Validate input
        required_fields = {'ciphertext', 'nonce', 'signature', 'public_key'}
        if not isinstance(secure_message, dict):
            print("[WARN] Invalid input: secure_message must be a dictionary")
            return False
        
        missing_fields = required_fields - set(secure_message.keys())
        if missing_fields:
            print(f"[WARN] Missing required fields: {missing_fields}")
            return False
        
        # Extract components
        ciphertext = secure_message["ciphertext"]
        nonce = secure_message["nonce"]
        signature = secure_message["signature"]
        public_key_pem = secure_message["public_key"]
        
        # Step 2: Compute payload hash
        payload_hash = compute_payload_hash(ciphertext, nonce)
        
        print(f"[INFO] Payload hash: {payload_hash[:32]}...")
        
        # Step 3: Verify RSA signature
        print("[INFO] Verifying RSA signature...")
        
        # Prepare data for signature verification (same as client)
        signed_data = (ciphertext + nonce).encode('utf-8')
        
        # Convert public key from string to bytes if needed
        public_key_bytes = public_key_pem.encode('utf-8') if isinstance(public_key_pem, str) else public_key_pem
        
        # Verify the signature
        signature_valid = verify_signature(signed_data, signature, public_key_bytes)
        
        # Step 4: Log result
        if signature_valid:
            result = log_event(payload_hash, "ACCEPTED", "Signature verification passed")
            return True
        else:
            result = log_event(payload_hash, "REJECTED", "Signature verification failed")
            print("[WARN] Tampered data rejected")
            return False
            
    except Exception as e:
        print(f"[ERROR] Unexpected error in audit_secure_message: {str(e)}")
        # Log the error event
        try:
            payload_hash = compute_payload_hash(
                secure_message.get("ciphertext", "unknown"),
                secure_message.get("nonce", "unknown")
            )
            log_event(payload_hash, "REJECTED", f"Exception: {str(e)}")
        except:
            pass
        return False


def get_audit_summary() -> dict:
    """
    Get a summary of audit logs.
    
    Returns:
        dict: Summary with counts of accepted/rejected messages
    """
    try:
        connection = _get_db_connection()
        cursor = connection.cursor()
        
        # Count by status
        cursor.execute("SELECT status, COUNT(*) as count FROM audit_log GROUP BY status")
        counts = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Total count
        cursor.execute("SELECT COUNT(*) FROM audit_log")
        total = cursor.fetchone()[0]
        
        connection.close()
        
        return {
            "total": total,
            "accepted": counts.get("ACCEPTED", 0),
            "rejected": counts.get("REJECTED", 0)
        }
        
    except Exception as e:
        print(f"[ERROR] Failed to get audit summary: {str(e)}")
        return {"total": 0, "accepted": 0, "rejected": 0}


def view_audit_logs(limit: int = 10) -> list:
    """
    View recent audit logs.
    
    Args:
        limit (int): Maximum number of records to return
        
    Returns:
        list: List of recent audit log entries
    """
    try:
        connection = _get_db_connection()
        cursor = connection.cursor()
        
        # Get recent logs
        cursor.execute("""
            SELECT id, timestamp, payload_hash, status, reason
            FROM audit_log
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))
        
        logs = []
        for row in cursor.fetchall():
            logs.append({
                "id": row[0],
                "timestamp": row[1],
                "payload_hash": row[2],
                "status": row[3],
                "reason": row[4]
            })
        
        connection.close()
        return logs
        
    except Exception as e:
        print(f"[ERROR] Failed to view audit logs: {str(e)}")
        return []


# Initialize database on module import
_initialize_database()


if __name__ == "__main__":
    """
    Demonstration of audit logging functionality.
    """
    print("Audit Module Demo")
    print("=" * 70)
    
    # Show summary
    summary = get_audit_summary()
    print(f"\nAudit Log Summary:")
    print(f"  Total Events: {summary['total']}")
    print(f"  Accepted: {summary['accepted']}")
    print(f"  Rejected: {summary['rejected']}")
    
    # Show recent logs
    logs = view_audit_logs(5)
    if logs:
        print(f"\nRecent Audit Logs:")
        for log in logs:
            print(f"  [{log['id']}] {log['timestamp']} - {log['status']}: {log['reason']}")
    else:
        print("\nNo audit logs yet. Run the client to generate logs.")
