import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from core.secrets_vault import SecretsVault
    HAS_CRYPTO = True
except Exception:
    HAS_CRYPTO = False

@unittest.skipUnless(HAS_CRYPTO, "cryptography indisponivel")
class SecretsVaultTests(unittest.TestCase):
    def setUp(self):
        self.v = SecretsVault(key_dir=tempfile.mkdtemp())
    def test_roundtrip_cifrado(self):
        self.v.salvar_secret("svc", "api_key", "segredo123")
        self.assertEqual(self.v.obter_secret("svc", "api_key"), "segredo123")
    def test_default_quando_ausente(self):
        self.assertIsNone(self.v.obter_secret("nao", "x"))
        self.assertEqual(self.v.obter_secret("nao", "x", "fallback"), "fallback")

if __name__ == "__main__":
    unittest.main()
