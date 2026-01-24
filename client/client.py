"""
Secure client application.

This module demonstrates a complete secure workflow:
1. Generate AES-256 encryption key
2. Encrypt JSON payload using AES-256-GCM
3. Generate RSA key pair
4. Sign the encrypted payload + nonce using RSA private key
5. Verify the digital signature locally
6. Package and output secure message for server transmission
7. Send secure message to mock server for verification and decryption
"""

import json
import base64
import sys
from pathlib import Path
from crypto_utils import (
    generate_aes_key,
    encrypt_json_payload,
    generate_rsa_key_pair,
    sign_data,
    verify_signature
)

# Add server directory to path for importing mock_server
sys.path.insert(0, str(Path(__file__).parent.parent))
from server.mock_server import process_secure_message


def build_sample_payload() -> dict:
    """
    Build a sample JSON payload for demonstration.
    
    Returns:
        dict: Sample payload with user data
    """
    return {
        "user_id": "12345",
        "email": "user@example.com",
        "action": "data_transfer",
        "timestamp": "2026-01-24T10:30:00Z",
        "data": {
            "sensitive_info": "This data is confidential"
        }
    }


def main():
    """
    Main entry point for the secure client.
    
    Demonstrates the full encryption and signing workflow.
    """
    print("=" * 70)
    print("SECURE CLIENT - Encryption & Digital Signature Demo")
    print("=" * 70)
    
    # Step 1: Define sample JSON payload
    print("\n[1] Preparing JSON payload...")
    payload = build_sample_payload()
    payload_json = json.dumps(payload)
    print(f"Payload: {payload_json}")
    
    # Step 2: Generate AES-256 encryption key
    print("\n[2] Generating AES-256 encryption key...")
    aes_key = generate_aes_key()
    print(f"[OK] AES key generated (32 bytes)")
    
    # Step 3: Encrypt the payload using AES-256-GCM
    print("\n[3] Encrypting payload with AES-256-GCM...")
    encrypted_payload, nonce = encrypt_json_payload(payload_json, aes_key)
    print(f"[OK] Encryption successful")
    print(f"  Encrypted payload: {encrypted_payload[:80]}...")
    print(f"  Nonce (base64): {nonce}")
    
    # Step 4: Generate RSA key pair (2048-bit)
    print("\n[4] Generating RSA key pair (2048-bit)...")
    private_key_pem, public_key_pem = generate_rsa_key_pair()
    print(f"[OK] RSA key pair generated")
    
    # Step 5: Sign the encrypted payload AND nonce together
    print("\n[5] Signing encrypted payload + nonce with RSA private key (SHA-256)...")
    # Concatenate ciphertext and nonce for signing
    signed_data = (encrypted_payload + nonce).encode('utf-8')
    digital_signature = sign_data(signed_data, private_key_pem)
    print(f"[OK] Digital signature generated")
    
    # Step 6: Verify the digital signature
    print("\n[6] Verifying digital signature...")
    signature_valid = verify_signature(signed_data, digital_signature, public_key_pem)
    if signature_valid:
        print(f"[OK] Signature verification successful")
    else:
        print(f"[FAIL] Signature verification failed")
    
    # Step 7: Package secure message for transmission
    print("\n[7] Packaging secure message...")
    # Step 7: Package secure message for transmission
    print("\n[7] Packaging secure message...")
    secure_message = {
        "ciphertext": encrypted_payload,
        "nonce": nonce,
        "signature": digital_signature,
        "public_key": public_key_pem.decode('utf-8')
    }
    print(f"[OK] Secure message created")
    
    # Step 8: Display results
    print("\n" + "=" * 70)
    print("SECURE MESSAGE TO SEND TO SERVER")
    print("=" * 70)
    print(json.dumps(secure_message, indent=2))
    
    print("\n" + "=" * 70)
    print("ADDITIONAL INFORMATION")
    print("=" * 70)
    
    print("\n[ENCRYPTED PAYLOAD (Base64)]")
    print(encrypted_payload)
    
    print("\n[NONCE (Base64)]")
    print(nonce)
    
    print("\n[DIGITAL SIGNATURE (Base64)]")
    print(digital_signature)
    
    print("\n[RSA PUBLIC KEY (for verification)]")
    print(public_key_pem.decode('utf-8'))
    
    # Step 9: Security notes
    print("=" * 70)
    print("SECURITY NOTES")
    print("=" * 70)
    print("""
✓ AES-256-GCM provides authenticated encryption
  - Encrypts data with 256-bit key strength
  - Authenticates encrypted data (detects tampering)
  - Random nonce for each encryption operation

✓ RSA-2048 provides digital signature
  - Uses RSA-PSS padding (secure variant)
  - Signs with SHA-256 hash algorithm
  - Signature verified before transmission
  - Signature can be verified by recipient using public key

✓ Combined signing of ciphertext + nonce
  - Ensures both encrypted data and nonce integrity
  - Prevents tampering with either component

✓ Base64 encoding allows safe transmission of binary data

⚠ IMPORTANT:
  - Store AES key securely (e.g., environment variables, key vault)
  - Store private key securely (e.g., HSM, key management service)
  - Never commit secrets to version control
  - Use .env file for local development (add to .gitignore)
  - Recipient verifies signature before decrypting
    """)
    
    print("=" * 70)
    
    # Step 10: Send secure message to mock server for verification
    print("\n\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "SENDING TO MOCK SERVER FOR VERIFICATION" + " " * 14 + "║")
    print("╚" + "=" * 68 + "╝")
    
    # Call the mock server to verify and decrypt
    server_result = process_secure_message(secure_message, aes_key)
    
    # Print final result
    print("\n" + "=" * 70)
    print("CLIENT-SERVER EXCHANGE COMPLETE")
    print("=" * 70)
    
    if server_result["success"]:
        print("\n[OK] End-to-end secure communication successful!")
        print(f"[OK] Server verified signature and decrypted payload")
    else:
        print(f"\n[FAIL] Server rejected message: {server_result['error']}")


if __name__ == "__main__":
    main()
