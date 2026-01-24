"""
Audit system demonstration.

This script demonstrates the audit logging and tamper detection system
by creating test messages, verifying signatures, and showing audit logs.
"""

import json
import sys
from pathlib import Path

# Add paths for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from client.crypto_utils import (
    generate_aes_key,
    encrypt_json_payload,
    generate_rsa_key_pair,
    sign_data
)
from server.audit import audit_secure_message, get_audit_summary, view_audit_logs


def test_valid_message():
    """Test auditing a valid signed message."""
    print("\n" + "=" * 70)
    print("TEST 1: Valid Message with Correct Signature")
    print("=" * 70)
    
    # Generate keys
    aes_key = generate_aes_key()
    private_key_pem, public_key_pem = generate_rsa_key_pair()
    
    # Create and encrypt payload
    payload = {
        "user_id": "user001",
        "action": "data_access",
        "timestamp": "2026-01-24T10:00:00Z"
    }
    payload_json = json.dumps(payload)
    
    encrypted_payload, nonce = encrypt_json_payload(payload_json, aes_key)
    
    # Sign the combined data
    signed_data = (encrypted_payload + nonce).encode('utf-8')
    digital_signature = sign_data(signed_data, private_key_pem)
    
    # Create secure message
    secure_message = {
        "ciphertext": encrypted_payload,
        "nonce": nonce,
        "signature": digital_signature,
        "public_key": public_key_pem.decode('utf-8')
    }
    
    # Audit the message
    print("\n[INFO] Submitting valid message to audit system...")
    result = audit_secure_message(secure_message)
    
    if result:
        print("[OK] Message accepted and logged")
    else:
        print("[FAIL] Message rejected (unexpected)")


def test_tampered_ciphertext():
    """Test auditing a message with tampered ciphertext."""
    print("\n" + "=" * 70)
    print("TEST 2: Tampered Ciphertext")
    print("=" * 70)
    
    # Generate keys
    aes_key = generate_aes_key()
    private_key_pem, public_key_pem = generate_rsa_key_pair()
    
    # Create and encrypt payload
    payload = {
        "user_id": "user002",
        "action": "admin_access",
        "timestamp": "2026-01-24T10:05:00Z"
    }
    payload_json = json.dumps(payload)
    
    encrypted_payload, nonce = encrypt_json_payload(payload_json, aes_key)
    
    # Sign the combined data
    signed_data = (encrypted_payload + nonce).encode('utf-8')
    digital_signature = sign_data(signed_data, private_key_pem)
    
    # TAMPER with the ciphertext
    tampered_ciphertext = encrypted_payload[:-10] + ("A" if encrypted_payload[-10] != "A" else "B") + encrypted_payload[-9:]
    
    # Create secure message with tampered data
    secure_message = {
        "ciphertext": tampered_ciphertext,
        "nonce": nonce,
        "signature": digital_signature,
        "public_key": public_key_pem.decode('utf-8')
    }
    
    # Audit the message
    print("\n[INFO] Submitting tampered message to audit system...")
    result = audit_secure_message(secure_message)
    
    if not result:
        print("[OK] Tampered message rejected and logged")
    else:
        print("[FAIL] Tampered message accepted (unexpected)")


def test_tampered_signature():
    """Test auditing a message with tampered signature."""
    print("\n" + "=" * 70)
    print("TEST 3: Tampered Signature")
    print("=" * 70)
    
    # Generate keys
    aes_key = generate_aes_key()
    private_key_pem, public_key_pem = generate_rsa_key_pair()
    
    # Create and encrypt payload
    payload = {
        "user_id": "user003",
        "action": "config_change",
        "timestamp": "2026-01-24T10:10:00Z"
    }
    payload_json = json.dumps(payload)
    
    encrypted_payload, nonce = encrypt_json_payload(payload_json, aes_key)
    
    # Sign the combined data
    signed_data = (encrypted_payload + nonce).encode('utf-8')
    digital_signature = sign_data(signed_data, private_key_pem)
    
    # TAMPER with the signature
    tampered_signature = digital_signature[:-10] + "AAAAAAAAAA"
    
    # Create secure message with tampered signature
    secure_message = {
        "ciphertext": encrypted_payload,
        "nonce": nonce,
        "signature": tampered_signature,
        "public_key": public_key_pem.decode('utf-8')
    }
    
    # Audit the message
    print("\n[INFO] Submitting message with tampered signature to audit system...")
    result = audit_secure_message(secure_message)
    
    if not result:
        print("[OK] Message with tampered signature rejected and logged")
    else:
        print("[FAIL] Message with tampered signature accepted (unexpected)")


def display_audit_summary():
    """Display audit summary and recent logs."""
    print("\n" + "=" * 70)
    print("AUDIT LOG SUMMARY")
    print("=" * 70)
    
    summary = get_audit_summary()
    print(f"\nTotal Events: {summary['total']}")
    print(f"Accepted: {summary['accepted']}")
    print(f"Rejected: {summary['rejected']}")
    
    print("\n" + "-" * 70)
    print("Recent Audit Logs (Last 10):")
    print("-" * 70)
    
    logs = view_audit_logs(10)
    
    if logs:
        for log in logs:
            hash_preview = log['payload_hash'][:16] + "..." if len(log['payload_hash']) > 16 else log['payload_hash']
            print(f"\n[{log['id']}] {log['timestamp']}")
            print(f"    Status: {log['status']}")
            print(f"    Hash: {hash_preview}")
            print(f"    Reason: {log['reason']}")
    else:
        print("No audit logs found.")


def main():
    """Run all audit system tests."""
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 16 + "AUDIT LOGGING & TAMPER DETECTION DEMO" + " " * 16 + "║")
    print("╚" + "=" * 68 + "╝")
    
    # Run tests
    test_valid_message()
    test_tampered_ciphertext()
    test_tampered_signature()
    
    # Display summary
    display_audit_summary()
    
    print("\n" + "=" * 70)
    print("Demo Complete")
    print("=" * 70)
    print("\nKey Features Demonstrated:")
    print("✓ Valid messages accepted and logged")
    print("✓ Tampered ciphertext detected and rejected")
    print("✓ Tampered signatures detected and rejected")
    print("✓ All events (accepted/rejected) stored in database")
    print("✓ Persistent audit trail for compliance and forensics")
    print("\n")


if __name__ == "__main__":
    main()
