"""
Cryptographic utilities for secure data encryption and signing.

This module provides functions for:
- AES-256-GCM encryption
- RSA key pair generation
- Digital signature creation using RSA-SHA256
- Base64 encoding for binary outputs
"""

import os
import base64
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import serialization


def generate_aes_key() -> bytes:
    """
    Generate a random 256-bit (32-byte) AES key.
    
    Returns:
        bytes: A 32-byte random key suitable for AES-256 encryption
    """
    return os.urandom(32)


def encrypt_json_payload(payload: str, key: bytes) -> tuple[str, str]:
    """
    Encrypt a JSON payload using AES-256-GCM.
    
    AES-GCM provides both confidentiality and authenticity through
    authenticated encryption. The nonce is randomly generated for each
    encryption operation.
    
    Args:
        payload (str): JSON payload as a string
        key (bytes): 32-byte AES-256 key
        
    Returns:
        tuple[str, str]: (base64_encoded_ciphertext, base64_encoded_nonce)
                        Both components are base64-encoded for safe transmission
    """
    # Generate a random 96-bit (12-byte) nonce for GCM
    nonce = os.urandom(12)
    
    # Initialize the cipher with the key
    cipher = AESGCM(key)
    
    # Encrypt the payload
    payload_bytes = payload.encode('utf-8')
    ciphertext = cipher.encrypt(nonce, payload_bytes, None)
    
    # Base64 encode for safe transmission/storage
    encoded_ciphertext = base64.b64encode(ciphertext).decode('utf-8')
    encoded_nonce = base64.b64encode(nonce).decode('utf-8')
    
    return encoded_ciphertext, encoded_nonce


def generate_rsa_key_pair() -> tuple[bytes, bytes]:
    """
    Generate an RSA key pair (2048-bit).
    
    Returns:
        tuple[bytes, bytes]: (private_key_pem, public_key_pem)
                            Both keys are in PEM format for easy storage/transmission
    """
    # Generate a 2048-bit RSA key pair
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )
    
    public_key = private_key.public_key()
    
    # Serialize keys to PEM format
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    
    return private_pem, public_pem


def sign_data(data: bytes, private_key_pem: bytes) -> str:
    """
    Sign data using RSA private key with SHA-256.
    
    Uses RSA-PSS padding for secure digital signatures.
    
    Args:
        data (bytes): Data to sign
        private_key_pem (bytes): Private key in PEM format
        
    Returns:
        str: Base64-encoded digital signature
    """
    # Load the private key from PEM format
    private_key = serialization.load_pem_private_key(
        private_key_pem,
        password=None
    )
    
    # Sign the data using RSA-PSS with SHA-256
    signature = private_key.sign(
        data,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )
    
    # Base64 encode the signature for safe transmission
    return base64.b64encode(signature).decode('utf-8')


def verify_signature(data: bytes, signature_b64: str, public_key_pem: bytes) -> bool:
    """
    Verify a digital signature using RSA public key with SHA-256.
    
    Args:
        data (bytes): Original data that was signed
        signature_b64 (str): Base64-encoded digital signature
        public_key_pem (bytes): Public key in PEM format
        
    Returns:
        bool: True if signature is valid, False otherwise
    """
    try:
        # Load the public key from PEM format
        public_key = serialization.load_pem_public_key(public_key_pem)
        
        # Decode the base64 signature
        signature = base64.b64decode(signature_b64)
        
        # Verify the signature using RSA-PSS with SHA-256
        public_key.verify(
            signature,
            data,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        
        return True
    except Exception:
        return False
