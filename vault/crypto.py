"""AES-256-GCM file encryption. Format: MAGIC | nonce(12) | ciphertext | tag(16)."""
import base64, os, tempfile
from pathlib import Path
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC, KEYTAG, CHUNK, EXT = b"UZSV1", "UZKEY1:", 64 * 1024, ".uzsv"
MAX_SIZE = 2**36 - 32  # GCM limit per message

class VaultError(Exception):
    pass

PWTAG = "UZKEY2:"  # password-protected key: salt(16) | nonce(12) | wrapped key(48)

class NeedPassword(VaultError):
    pass

def _wrapper(password, salt):
    return AESGCM(Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode()))

def save_new_key(path, password=None):
    key = os.urandom(32)
    if password:
        salt, nonce = os.urandom(16), os.urandom(12)
        blob, tag = salt + nonce + _wrapper(password, salt).encrypt(nonce, key, PWTAG.encode()), PWTAG
    else:
        blob, tag = key, KEYTAG
    try:
        with open(path, "x") as f:  # "x" never replaces an existing key
            f.write(tag + base64.b64encode(blob).decode())
    except FileExistsError:
        raise VaultError("That file already exists. Choose a new name.")

def load_key(path, password=None):
    try:
        with open(path, "rb") as f:
            text = f.read(300).decode("ascii").strip()
        tag = PWTAG if text.startswith(PWTAG) else KEYTAG
        blob = base64.b64decode(text.removeprefix(tag), validate=True)
    except (OSError, ValueError):
        raise VaultError("Could not read a valid key from that file.")
    if not text.startswith(tag) or len(blob) != (76 if tag == PWTAG else 32):
        raise VaultError("Not a UZ SecureVault key file.")
    if tag == KEYTAG:
        return blob
    if not password:
        raise NeedPassword("This key needs its password.")
    try:
        return _wrapper(password, blob[:16]).decrypt(blob[16:28], blob[28:], PWTAG.encode())
    except InvalidTag:
        raise VaultError("Wrong password, or the key file is damaged.")

def _publish(tmp, dst):
    if os.path.exists(dst):
        raise VaultError("Output already exists; nothing was overwritten.")
    os.rename(tmp, dst)

def encrypt_file(src, dst, key):
    if os.path.getsize(src) > MAX_SIZE:
        raise VaultError("File is too large (limit about 64 GB).")
    nonce = os.urandom(12)
    enc = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
    enc.authenticate_additional_data(MAGIC)
    fd, tmp = tempfile.mkstemp(dir=Path(dst).parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as out, open(src, "rb") as f:
            out.write(MAGIC + nonce)
            while block := f.read(CHUNK):
                out.write(enc.update(block))
            out.write(enc.finalize() + enc.tag)
        _publish(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

def decrypt_file(src, dst, key):
    """dst=None only verifies. Plaintext is released only after the tag checks out."""
    left = os.path.getsize(src) - len(MAGIC) - 12 - 16
    tmp = None
    try:
        with open(src, "rb") as f:
            if left < 0 or f.read(len(MAGIC)) != MAGIC:
                raise VaultError("Not a UZ SecureVault file, or it is damaged.")
            dec = Cipher(algorithms.AES(key), modes.GCM(f.read(12))).decryptor()
            dec.authenticate_additional_data(MAGIC)
            if dst:
                fd, tmp = tempfile.mkstemp(dir=Path(dst).parent, suffix=".part")
                os.close(fd)
            with open(tmp or os.devnull, "wb") as out:
                while left:
                    block = f.read(min(CHUNK, left))
                    if not block:
                        raise VaultError("File changed while reading.")
                    left -= len(block)
                    out.write(dec.update(block))
                dec.finalize_with_tag(f.read(16))
        if dst:
            _publish(tmp, dst)
    except InvalidTag:
        raise VaultError("Wrong key, or the file was modified or corrupted.")
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)
