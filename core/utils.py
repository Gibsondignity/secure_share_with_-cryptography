
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
import os

def generate_fernet_key():
    return Fernet.generate_key()


def encrypt_file(file_obj):
    """
    Encrypts a Django UploadedFile and returns encrypted data + key.
    Handles both in-memory and temporary files safely.
    """
    try:
        # Generate Fernet key
        key = Fernet.generate_key()
        f = Fernet(key)

        # Read file data
        file_obj.seek(0)  # Ensure we're reading from the beginning
        file_data = file_obj.read()

        if isinstance(file_data, str):
            file_data = file_data.encode('utf-8')

        # Encrypt data
        encrypted_data = f.encrypt(file_data)

        # Return encrypted binary data and key (both bytes)
        return encrypted_data, key

    except Exception as e:
        raise Exception(f"Encryption failed: {str(e)}")
    


def decrypt_file(encrypted_data, key):
    f = Fernet(key)
    return f.decrypt(encrypted_data)

# RSA Key generation (per user)
def generate_rsa_keys():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    return private_key, public_key

def serialize_public_key(public_key):
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

def serialize_private_key(private_key, password=None):
    enc = serialization.BestAvailableEncryption(password or os.urandom(32)) if password else serialization.NoEncryption()
    return private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=enc
    )

def load_public_key(key_bytes):
    return serialization.load_pem_public_key(key_bytes)



def rsa_encrypt(data: bytes, public_key) -> bytes:
    """
    Encrypts data (e.g., Fernet key) using RSA public key.
    """
    if not isinstance(data, bytes):
        raise TypeError("Data must be bytes")
    return public_key.encrypt(
        data,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )