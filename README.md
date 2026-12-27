# UZ SecureVault (Windows 11)
1. Install Python 3.10+ (tick "Add to PATH").
2. In this folder: `pip install -r requirements.txt`
3. Run: `python main.py`
4. Test: `python -m unittest discover tests -v` (needs tests/__init__.py, included)

## Demo
Keys > generate key. Encrypt a file. Decrypt it and compare. Then try a different key, and an edited .uzsv file: both must be rejected.
