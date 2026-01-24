"""
Mock server implementation for verifying and decrypting secure messages.

This module simulates a backend server that:
1. Receives a secure_message dictionary from the client
2. Verifies the digital signature using the client's RSA public key
3. Decrypts the AES-256-GCM encrypted payload
4. Validates data integrity and detects tampering
5. Returns the decrypted JSON payload or error state

The server performs:
- Signature verification: Uses RSA-PSS with SHA-256 over (ciphertext + nonce)
- Decryption: Uses AES-256-GCM with the provided key and nonce
- Error handling: Gracefully handles tampering and wrong keys without raising exceptions

This is a LOCAL SIMULATION - not a real web server. No Flask or HTTP framework is used.
"""

import json
import base64
import sys
from pathlib import Path

# Add the client directory to the path for importing crypto_utils
sys.path.insert(0, str(Path(__file__).parent.parent))

from client.crypto_utils import verify_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def decrypt_aes_gcm(ciphertext_b64: str, nonce_b64: str, key: bytes) -> tuple[bool, str]:
    """
    Decrypt an AES-256-GCM encrypted payload.
    
    Args:
        ciphertext_b64 (str): Base64-encoded ciphertext
        nonce_b64 (str): Base64-encoded nonce
        key (bytes): 32-byte AES-256 key
        
    Returns:
        tuple[bool, str]: (success, decrypted_payload_or_error_message)
                         If success is True, second element is decrypted JSON string
                         If success is False, second element is error message
    """
    try:
        # Decode base64 components
        ciphertext = base64.b64decode(ciphertext_b64)
        nonce = base64.b64decode(nonce_b64)
        
        # Validate key size
        if len(key) != 32:
            return False, "Error: AES key must be 32 bytes (256-bit)"
        
        # Validate nonce size
        if len(nonce) != 12:
            return False, "Error: Nonce must be 12 bytes for GCM"
        
        # Initialize the cipher
        cipher = AESGCM(key)
        
        # Decrypt the payload
        plaintext = cipher.decrypt(nonce, ciphertext, None)
        
        # Decode to UTF-8 string
        payload_str = plaintext.decode('utf-8')
        
        return True, payload_str
        
    except base64.binascii.Error as e:
        return False, f"Error: Invalid base64 encoding - {str(e)}"
    except ValueError as e:
        # This occurs when AES-GCM authentication fails (wrong key or tampered data)
        return False, f"Error: AES-GCM decryption failed - Data tampered or wrong key"
    except UnicodeDecodeError as e:
        return False, f"Error: Decrypted data is not valid UTF-8 - {str(e)}"
    except Exception as e:
        # Catch other exceptions that might occur during decryption
        error_msg = str(e)
        if not error_msg:
            return False, "Error: AES-GCM decryption failed - Data tampered or wrong key"
        return False, f"Error: Decryption error - {error_msg}"


def process_secure_message(secure_message: dict, aes_key: bytes) -> dict:
    """
    Process a secure message from the client: verify signature and decrypt payload.
    
    Workflow:
    1. Extract components from secure_message
    2. Verify digital signature over (ciphertext + nonce)
    3. If verification fails, reject and return error
    4. If verification passes, decrypt the AES-256-GCM encrypted payload
    5. Validate decryption and return result
    
    Args:
        secure_message (dict): Dictionary containing:
            - ciphertext (str): Base64-encoded encrypted payload
            - nonce (str): Base64-encoded nonce
            - signature (str): Base64-encoded digital signature
            - public_key (str): PEM-encoded RSA public key
        aes_key (bytes): 32-byte AES-256 key for decryption
        
    Returns:
        dict: Result dictionary with structure:
            {
                "success": bool,
                "status": str,
                "signature_valid": bool,
                "decrypted_payload": dict or None,
                "error": str or None
            }
    """
    result = {
        "success": False,
        "status": "",
        "signature_valid": False,
        "decrypted_payload": None,
        "error": None
    }
    
    try:
        # Step 1: Validate input
        print("\n" + "=" * 70)
        print("MOCK SERVER - Processing Secure Message")
        print("=" * 70)
        
        print("\n[1] Validating input...")
        required_fields = {"ciphertext", "nonce", "signature", "public_key"}
        if not isinstance(secure_message, dict):
            result["status"] = "REJECTED"
            result["error"] = "Invalid input: secure_message must be a dictionary"
            print(f"✗ {result['error']}")
            return result
        
        missing_fields = required_fields - set(secure_message.keys())
        if missing_fields:
            result["status"] = "REJECTED"
            result["error"] = f"Missing required fields: {missing_fields}"
            print(f"✗ {result['error']}")
            return result
        
        print("[OK] Input validation passed")
        
        # Step 2: Extract components
        print("\n[2] Extracting message components...")
        ciphertext = secure_message["ciphertext"]
        nonce = secure_message["nonce"]
        signature = secure_message["signature"]
        public_key_pem = secure_message["public_key"]
        
        print(f"[OK] Ciphertext length: {len(ciphertext)} chars")
        print(f"[OK] Nonce (base64): {nonce}")
        print(f"[OK] Signature length: {len(signature)} chars")
        print(f"[OK] Public key received")
        
        # Step 3: Verify digital signature
        print("\n[3] Verifying digital signature...")
        
        # Prepare data for signature verification (ciphertext + nonce)
        signed_data = (ciphertext + nonce).encode('utf-8')
        
        # Convert public key from string to bytes
        public_key_bytes = public_key_pem.encode('utf-8') if isinstance(public_key_pem, str) else public_key_pem
        
        # Verify the signature
        signature_valid = verify_signature(signed_data, signature, public_key_bytes)
        result["signature_valid"] = signature_valid
        
        if not signature_valid:
            result["status"] = "REJECTED"
            result["error"] = "Digital signature verification failed"
            print(f"[FAIL] Signature verification FAILED")
            print(f"[WARN] Message rejected - possible tampering detected")
            return result
        
        print(f"[OK] Signature verification PASSED")
        print(f"[OK] Message authenticity confirmed")
        
        # Step 4: Decrypt the payload
        print("\n[4] Decrypting AES-256-GCM payload...")
        
        decrypt_success, decrypt_result = decrypt_aes_gcm(ciphertext, nonce, aes_key)
        
        if not decrypt_success:
            result["status"] = "REJECTED"
            result["error"] = decrypt_result
            print(f"[FAIL] {decrypt_result}")
            return result
        
        print(f"[OK] Decryption successful")
        
        # Step 5: Parse and validate JSON
        print("\n[5] Parsing decrypted payload...")
        
        try:
            decrypted_payload = json.loads(decrypt_result)
            print(f"[OK] Valid JSON payload parsed")
            result["decrypted_payload"] = decrypted_payload
        except json.JSONDecodeError as e:
            result["status"] = "ERROR"
            result["error"] = f"Decrypted data is not valid JSON: {str(e)}"
            print(f"[FAIL] {result['error']}")
            return result
        
        # Step 6: Success
        result["success"] = True
        result["status"] = "ACCEPTED"
        
        print("\n" + "=" * 70)
        print("DECRYPTED PAYLOAD")
        print("=" * 70)
        print(json.dumps(decrypted_payload, indent=2))
        
        print("\n" + "=" * 70)
        print("RESULT SUMMARY")
        print("=" * 70)
        print(f"Status: {result['status']}")
        print(f"Signature Valid: {'[OK] YES' if result['signature_valid'] else '[FAIL] NO'}")
        print(f"Decryption: [OK] SUCCESS")
        print(f"Payload Fields: {', '.join(decrypted_payload.keys())}")
        print("=" * 70)
        
        return result
        
    except Exception as e:
        # Catch any unexpected exceptions
        result["status"] = "ERROR"
        result["error"] = f"Unexpected error: {str(e)}"
        print(f"\n[ERROR] Unexpected error: {result['error']}")
        return result


if __name__ == "__main__":
    """
    Example usage of the mock server.
    
    This demonstrates verifying and decrypting a secure message.
    """
    print("Mock Server Module")
    print("This module is designed to be imported and used by other scripts.")
    print("See client.py or tests for example usage.")
