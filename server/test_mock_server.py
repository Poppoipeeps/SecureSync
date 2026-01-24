"""
Test suite for mock server verification and tamper detection.

This script demonstrates:
1. Successful verification with correct key and signature
2. Tampering detection (modified ciphertext)
3. Wrong AES key detection
4. Missing fields validation
"""

import json
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from client.crypto_utils import (
    generate_aes_key,
    encrypt_json_payload,
    generate_rsa_key_pair,
    sign_data
)
from server.mock_server import process_secure_message


def create_test_message():
    """Create a secure message for testing."""
    # Generate keys
    aes_key = generate_aes_key()
    private_key_pem, public_key_pem = generate_rsa_key_pair()
    
    # Create and encrypt payload
    payload = {
        "user_id": "test_user",
        "action": "test_action",
        "data": "sensitive test data"
    }
    payload_json = json.dumps(payload)
    
    encrypted_payload, nonce = encrypt_json_payload(payload_json, aes_key)
    
    # Sign the combined data
    signed_data = (encrypted_payload + nonce).encode('utf-8')
    digital_signature = sign_data(signed_data, private_key_pem)
    
    # Package into secure message
    secure_message = {
        "ciphertext": encrypted_payload,
        "nonce": nonce,
        "signature": digital_signature,
        "public_key": public_key_pem.decode('utf-8')
    }
    
    return secure_message, aes_key


def test_1_valid_message():
    """Test 1: Process valid message with correct key."""
    print("\n\n")
    print("=" * 70)
    print("TEST 1: Valid Message with Correct Key")
    print("=" * 70)
    
    secure_message, aes_key = create_test_message()
    result = process_secure_message(secure_message, aes_key)
    
    assert result["success"] == True, "Test 1 failed: Message should be accepted"
    assert result["signature_valid"] == True, "Test 1 failed: Signature should be valid"
    print("\n[PASS] TEST 1 PASSED: Valid message processed successfully")


def test_2_tampering_detection():
    """Test 2: Detect tampering with ciphertext modification."""
    print("\n\n")
    print("=" * 70)
    print("TEST 2: Tampered Ciphertext Detection")
    print("=" * 70)
    
    secure_message, aes_key = create_test_message()
    
    # Tamper with the ciphertext (flip a character)
    ciphertext = secure_message["ciphertext"]
    tampered_ciphertext = ciphertext[:-10] + ("A" if ciphertext[-10] != "A" else "B") + ciphertext[-9:]
    secure_message["ciphertext"] = tampered_ciphertext
    
    result = process_secure_message(secure_message, aes_key)
    
    assert result["success"] == False, "Test 2 failed: Tampered message should be rejected"
    assert result["signature_valid"] == False, "Test 2 failed: Signature should be invalid"
    print("\n[PASS] TEST 2 PASSED: Tampering detected and message rejected")


def test_3_wrong_key():
    """Test 3: Detect wrong AES key."""
    print("\n\n")
    print("=" * 70)
    print("TEST 3: Wrong AES Key Detection")
    print("=" * 70)
    
    secure_message, correct_aes_key = create_test_message()
    
    # Use a different (wrong) AES key
    wrong_aes_key = generate_aes_key()
    
    result = process_secure_message(secure_message, wrong_aes_key)
    
    assert result["success"] == False, "Test 3 failed: Message with wrong key should be rejected"
    assert result["signature_valid"] == True, "Test 3 failed: Signature verification should pass"
    assert "tampered or wrong key" in result["error"].lower(), "Test 3 failed: Error should mention wrong key"
    print("\n[PASS] TEST 3 PASSED: Wrong key detected during decryption")


def test_4_missing_fields():
    """Test 4: Validate required fields."""
    print("\n\n")
    print("=" * 70)
    print("TEST 4: Missing Required Fields Validation")
    print("=" * 70)
    
    secure_message, aes_key = create_test_message()
    
    # Remove signature field
    del secure_message["signature"]
    
    result = process_secure_message(secure_message, aes_key)
    
    assert result["success"] == False, "Test 4 failed: Message with missing fields should be rejected"
    assert "missing" in result["error"].lower(), "Test 4 failed: Error should mention missing fields"
    print("\n[PASS] TEST 4 PASSED: Missing fields validation works correctly")


def test_5_nonce_tampering():
    """Test 5: Detect tampering with nonce."""
    print("\n\n")
    print("=" * 70)
    print("TEST 5: Tampered Nonce Detection")
    print("=" * 70)
    
    secure_message, aes_key = create_test_message()
    
    # Tamper with the nonce
    secure_message["nonce"] = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=="
    
    result = process_secure_message(secure_message, aes_key)
    
    assert result["success"] == False, "Test 5 failed: Message with tampered nonce should be rejected"
    print("\n[PASS] TEST 5 PASSED: Nonce tampering detected")


def run_all_tests():
    """Run all test cases."""
    print("\n")
    print("=" * 70)
    print("MOCK SERVER TEST SUITE")
    print("=" * 70)
    
    try:
        test_1_valid_message()
        test_2_tampering_detection()
        test_3_wrong_key()
        test_4_missing_fields()
        test_5_nonce_tampering()
        
        print("\n\n")
        print("=" * 70)
        print("ALL TESTS PASSED [OK]")
        print("=" * 70)
        print("\n")
        
    except AssertionError as e:
        print(f"\n\n[FAIL] TEST FAILED: {str(e)}")
        print("\n")


if __name__ == "__main__":
    run_all_tests()
