import os
import base64
import json
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes

class SecretsVault:
    def __init__(self, key_dir=".kael_keys"):
        self.key_dir = key_dir
        os.makedirs(self.key_dir, exist_ok=True)
        self.private_key_path = os.path.join(self.key_dir, "private.pem")
        self.public_key_path = os.path.join(self.key_dir, "public.pem")
        self._load_or_generate_keys()

    def _load_or_generate_keys(self):
        if not os.path.exists(self.private_key_path):
            private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            with open(self.private_key_path, "wb") as f:
                f.write(private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                ))
            with open(self.public_key_path, "wb") as f:
                f.write(private_key.public_key().public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                ))

    def encrypt(self, data: str) -> bytes:
        with open(self.public_key_path, "rb") as f:
            public_key = serialization.load_pem_public_key(f.read())
        return public_key.encrypt(
            data.encode('utf-8'),
            padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
        )

    def decrypt(self, ciphertext: bytes) -> str:
        with open(self.private_key_path, "rb") as f:
            private_key = serialization.load_pem_private_key(f.read(), password=None)
        return private_key.decrypt(
            ciphertext,
            padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
        ).decode('utf-8')


    def _secrets_path(self):
        return os.path.join(self.key_dir, "secrets.json")

    def _load_secrets(self):
        try:
            with open(self._secrets_path(), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def salvar_secret(self, service, key, value):
        data = self._load_secrets()
        data.setdefault(service, {})[key] = base64.b64encode(self.encrypt(value)).decode("ascii")
        with open(self._secrets_path(), "w", encoding="utf-8") as f:
            json.dump(data, f)
        try:
            os.chmod(self._secrets_path(), 0o600)
        except Exception:
            pass

    def obter_secret(self, service, key, default=None):
        data = self._load_secrets()
        enc = data.get(service, {}).get(key)
        if enc:
            try:
                return self.decrypt(base64.b64decode(enc))
            except Exception:
                pass
        for path in ("data/secrets.json", "config_apis.json"):
            try:
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
            except Exception:
                continue
            if isinstance(d, dict):
                svc = d.get(service) or d.get("providers", {}).get(service)
                if isinstance(svc, dict) and key in svc:
                    return svc[key]
        return default


vault = SecretsVault()
