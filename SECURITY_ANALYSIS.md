# Security analysis

## Weaknesses in the original specification and how this build handles them
| Risk | Handling |
|---|---|
| Fernet reads the whole file into memory | AES-256-GCM in 64 KB chunks |
| Streaming GCM can emit unverified plaintext | Temporary file, renamed only after the tag is verified |
| Partial output after an error | Temporary file removed |
| Overwriting files or keys | Existing outputs and keys are refused |
| Unprotected key file | New keys are wrapped with a password (scrypt + AES-GCM). Older keys without a password still open |
| History reveals file names | Names only, can be cleared; database is not encrypted |
| Original plaintext stays after encryption | **Not fixed.** User is told; reliable wiping on SSDs is not guaranteed |

## Other limitations
- Malware or another user on the same account can read the key or plaintext.
- File name and size are not hidden.
- A forced shutdown may leave a .part file; after decryption it can contain plaintext.
- Keys stay in process memory; Python cannot reliably wipe them.

## Future work
Encrypted history, file name hiding.
