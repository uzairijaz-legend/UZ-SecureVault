import os, tempfile, unittest
from pathlib import Path
from vault import crypto

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); d = Path(self.t.name)
        self.src, self.enc, self.out, self.k, self.k2 = (d / n for n in ("a.bin", "a.uzsv", "a.out", "a.key", "b.key"))
        self.src.write_bytes(os.urandom(200_000))
        crypto.save_new_key(self.k); crypto.save_new_key(self.k2)
        self.key = crypto.load_key(self.k)
        crypto.encrypt_file(self.src, self.enc, self.key)
    def tearDown(self): self.t.cleanup()
    def fails(self, fn, *a):
        with self.assertRaises(crypto.VaultError): fn(*a)
        self.assertFalse(self.out.exists())
        self.assertFalse(list(Path(self.t.name).glob("*.part")))
    def test_roundtrip(self):
        crypto.decrypt_file(self.enc, self.out, self.key)
        self.assertEqual(self.src.read_bytes(), self.out.read_bytes())
    def test_wrong_key(self): self.fails(crypto.decrypt_file, self.enc, self.out, crypto.load_key(self.k2))
    def test_tampered(self):
        b = bytearray(self.enc.read_bytes()); b[100] ^= 1; self.enc.write_bytes(b)
        self.fails(crypto.decrypt_file, self.enc, self.out, self.key)
    def test_truncated(self):
        self.enc.write_bytes(self.enc.read_bytes()[:10]); self.fails(crypto.decrypt_file, self.enc, self.out, self.key)
    def test_no_overwrite(self):
        self.fails(crypto.encrypt_file, self.src, self.enc, self.key)
        self.fails(crypto.save_new_key, self.k)
    def test_bad_key(self):
        self.k.write_text("junk"); self.fails(crypto.load_key, self.k)
    def test_missing(self):
        with self.assertRaises(OSError): crypto.encrypt_file("nope", self.out, self.key)
    def test_password_key(self):
        p = Path(self.t.name) / "p.key"; crypto.save_new_key(p, "correct-horse")
        self.assertEqual(len(crypto.load_key(p, "correct-horse")), 32)
        self.fails(crypto.load_key, p, "wrong-password")
        self.fails(crypto.load_key, p)
    def test_verify(self): crypto.decrypt_file(self.enc, None, self.key)

if __name__ == "__main__": unittest.main()
