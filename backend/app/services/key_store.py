# backend/app/services/key_store.py
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SigningResult:
    signature: bytes
    key_id: str
    algorithm: str


class KeyStore(ABC):
    @abstractmethod
    def sign(self, data: bytes, key_id: str) -> SigningResult: ...
    @abstractmethod
    def public_key_pem(self, key_id: str) -> str: ...


class HsmKeyStore(KeyStore):
    """
    PKCS#11 or vendor-specific HSM client. The private key never leaves
    the HSM; `sign` is a remote procedure call.
    """
    def __init__(self, pkcs11_lib: str, slot: int, pin: str):
        self.pkcs11_lib = pkcs11_lib
        self.slot = slot
        self.pin = pin

    def sign(self, data: bytes, key_id: str) -> SigningResult:
        # call HSM C_Sign or vendor SDK
        ...

    def public_key_pem(self, key_id: str) -> str:
        # export only the public key
        ...


class LocalKeyStore(KeyStore):
    """
    Development only: PEM file on disk. Never use in production for
    firmware signing keys.
    """
    def __init__(self, key_dir: str):
        self.key_dir = key_dir

    def sign(self, data: bytes, key_id: str) -> SigningResult:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
        with open(f"{self.key_dir}/{key_id}.pem", "rb") as f:
            key = serialization.load_pem_private_key(f.read(), password=None)
        sig = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
        return SigningResult(signature=sig, key_id=key_id, algorithm="RSA2048")

    def public_key_pem(self, key_id: str) -> str:
        from cryptography.hazmat.primitives import serialization
        with open(f"{self.key_dir}/{key_id}.pem", "rb") as f:
            key = serialization.load_pem_private_key(f.read(), password=None)
        return key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode()