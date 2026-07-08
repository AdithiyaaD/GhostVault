import os
from argon2.low_level import hash_secret_raw, Type
from Crypto.Cipher import AES


def derive_key(password: str, salt: bytes) -> bytes:
    key = hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        time_cost=3,
        memory_cost=65536,      
        parallelism=2,
        hash_len=32,
        type=Type.ID
    )
    return key


def encrypt_file(plaintext: bytes, password: str) -> dict:
    salt  = os.urandom(16)
    nonce = os.urandom(16)
    key   = derive_key(password, salt)

    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=16)
    ciphertext, tag = cipher.encrypt_and_digest(plaintext)

    return {
        "salt":       salt,
        "nonce":      nonce,
        "ciphertext": ciphertext,
        "tag":        tag,
    }


def decrypt_file(ciphertext: bytes, nonce: bytes, tag: bytes,
                 salt: bytes, password: str) -> bytes:
    key = derive_key(password, salt)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=16)

    try:
        plaintext = cipher.decrypt_and_verify(ciphertext, tag)
    except ValueError:
        raise ValueError("Decryption failed: wrong password or tampered data.")

    return plaintext