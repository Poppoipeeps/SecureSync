# SecureSync - Secure Client with Encryption and Digital Signatures

A production-ready Python implementation of a secure client that encrypts and digitally signs data, with a mock server for verification and decryption.

## 🔐 Features

- **AES-256-GCM Encryption**: Authenticated encryption with 256-bit key strength
- **RSA-2048 Digital Signatures**: Sign data with SHA-256 and PSS padding
- **Tamper Detection**: Verify signature over combined ciphertext + nonce
- **Key Management**: Secure key generation and handling
- **Mock Server Verification**: Local simulation of server-side verification
- **Comprehensive Error Handling**: Graceful handling of tampering and wrong keys
- **No Hardcoded Secrets**: All sensitive data managed securely

## 📁 Project Structure

```
SecureSync/
├── client/
│   ├── __init__.py
│   ├── client.py           # Main secure client application
│   └── crypto_utils.py     # Cryptographic utilities
├── server/
│   ├── __init__.py
│   ├── mock_server.py      # Mock server for verification
│   └── test_mock_server.py # Test suite with tamper detection
├── .env.example            # Environment configuration template
├── requirements.txt        # Project dependencies
├── LICENSE
└── README.md
```

## 🚀 Quick Start

### Installation

```bash
# Clone or download the project
cd SecureSync

# Install dependencies
pip install -r requirements.txt
```

### Running the Secure Client

```bash
python client/client.py
```

This will:
1. Generate a 256-bit AES key
2. Encrypt a sample JSON payload
3. Generate a 2048-bit RSA key pair
4. Sign the encrypted payload + nonce
5. Verify the signature locally
6. Package the secure message
7. Send to mock server for verification
8. Display decrypted payload

### Running Tests

```bash
python server/test_mock_server.py
```

This will run 5 tests:
- **Test 1**: Valid message with correct key ✓
- **Test 2**: Tampered ciphertext detection ✓
- **Test 3**: Wrong AES key detection ✓
- **Test 4**: Missing fields validation ✓
- **Test 5**: Tampered nonce detection ✓

## 🔐 Security Architecture

### Encryption Flow

```
Original Payload (JSON)
         ↓
      AES-256-GCM Encryption (with random nonce)
         ↓
Ciphertext + Nonce (Base64 encoded)
         ↓
      RSA-2048 Sign (ciphertext + nonce)
         ↓
Digital Signature (Base64 encoded)
         ↓
Secure Message Package (JSON)
```

### Verification Flow

```
Secure Message Package
         ↓
   Verify RSA Signature
         ↓
Signature Valid? → No → REJECT & STOP
         ↓ YES
Decrypt AES-256-GCM
         ↓
Decryption Successful? → No → REJECT & STOP
         ↓ YES
Parse JSON Payload
         ↓
Return Decrypted Data
```

## 📋 File Responsibilities

### `client/crypto_utils.py`

Core cryptographic functions:

- `generate_aes_key()`: Creates 32-byte AES-256 key
- `encrypt_json_payload(payload, key)`: Encrypts with AES-GCM, returns (ciphertext, nonce)
- `generate_rsa_key_pair()`: Creates 2048-bit RSA keys
- `sign_data(data, private_key)`: Signs with RSA-PSS + SHA-256
- `verify_signature(data, signature, public_key)`: Verifies digital signature

### `client/client.py`

Main secure client:

- `build_sample_payload()`: Creates sample JSON payload
- `main()`: Orchestrates encryption, signing, and server communication
- Demonstrates complete workflow with detailed logging
- Sends secure message to mock server

### `server/mock_server.py`

Backend server simulation:

- `decrypt_aes_gcm(ciphertext, nonce, key)`: AES-GCM decryption with error handling
- `process_secure_message(secure_message, aes_key)`: Main server function
  - Validates input
  - Verifies digital signature
  - Decrypts payload
  - Returns result with detailed status

### `server/test_mock_server.py`

Comprehensive test suite:

- 5 test cases covering success and failure scenarios
- Demonstrates tamper detection
- Validates key error handling
- Tests field validation

## 🔒 Security Best Practices

✅ **AES-256-GCM**: Provides authenticated encryption (detects tampering)
✅ **Random Nonce**: Generated fresh for each encryption
✅ **RSA-PSS Padding**: Secure padding scheme for signatures
✅ **SHA-256 Hashing**: Strong hash algorithm for signatures
✅ **Combined Signing**: Signs both ciphertext AND nonce together
✅ **Base64 Encoding**: Safe transmission of binary data
✅ **No Hardcoded Secrets**: All keys generated or loaded securely
✅ **Error Handling**: Graceful handling without exposing sensitive info

## ⚠️ Important Notes

### For Local Development

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Add `.env` to `.gitignore`:
   ```
   .env
   secrets/
   *.pem
   *.key
   ```

3. Store keys in environment variables or secure vaults

### For Production

- Use Hardware Security Modules (HSM) for key storage
- Use Key Management Services (AWS KMS, Azure Key Vault, etc.)
- Never commit private keys to version control
- Implement proper certificate management
- Use TLS/HTTPS for network communication
- Implement rate limiting and request signing
- Add comprehensive logging and monitoring

## 🛡️ Tamper Detection

The system detects three types of attacks:

### 1. Signature Tampering

If the signature is modified, `verify_signature()` returns `False` and the message is rejected.

### 2. Ciphertext Tampering

Since signature covers (ciphertext + nonce), any modification to either is detected during signature verification.

### 3. Wrong AES Key

AES-GCM will fail to decrypt with wrong key, and error is caught with appropriate message.

## 📊 Output Example

```
SECURE MESSAGE TO SEND TO SERVER
{
  "ciphertext": "5ORWFcXTiNH0Sv5pU8hSjneBynkptzQ...",
  "nonce": "QMrDpUWXJ9DsDkrh",
  "signature": "kTPHu3OqLO8HQqocqGxS1fFLgv9ZAt2...",
  "public_key": "-----BEGIN PUBLIC KEY-----\n..."
}

MOCK SERVER - Processing Secure Message
[1] Validating input... ✓
[2] Extracting message components... ✓
[3] Verifying digital signature... ✓
[4] Decrypting AES-256-GCM payload... ✓
[5] Parsing decrypted payload... ✓

DECRYPTED PAYLOAD
{
  "user_id": "12345",
  "email": "user@example.com",
  "action": "data_transfer",
  "timestamp": "2026-01-24T10:30:00Z",
  "data": {
    "sensitive_info": "This data is confidential"
  }
}
```

## 📚 Dependencies

- `cryptography>=42.0.5`: Secure cryptographic operations
- `python-dotenv>=1.0.0`: Environment variable management

## 🧪 Testing

Run the comprehensive test suite:

```bash
python server/test_mock_server.py
```

Expected output: All 5 tests pass with detailed logging.

## 📝 License

See LICENSE file for details.

## 🤝 Support

For issues or questions, please refer to the code comments and docstrings which provide detailed explanations of each function and module.