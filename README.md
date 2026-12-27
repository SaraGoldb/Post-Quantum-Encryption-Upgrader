# Post-Quantum Encryption Upgrader

Find files protected by quantum-vulnerable RSA encryption, rank them by risk, and upgrade them to quantum-safe ML-KEM encryption.

> Status: in development. This is a learning project that uses fake data and test keys. Do not use it to protect real data.

## Why

- **A large enough quantum computer could break RSA.** Its security relies on the difficulty of factoring huge numbers, which a classical computer cannot solve in a feasible amount of time. However, Shor's algorithm solves the factoring problem quickly on a quantum computer. 
- **ML-KEM is the replacement.** It is a NIST-standardized key encapsulation mechanism based on module lattices which has no known efficient quantum attack.
- **Waiting is risky.** Attackers can copy encrypted data today and decrypt it later, so long-lived sensitive data should move first.


## How it works

```
Inventory -> Rank (SQL) -> Upgrade (API) -> Audit log (SQL)
```

Each file is encrypted with its own AES-256-GCM key. That key is protected ("wrapped") with RSA.

```
Before:  file key <- wrapped by RSA-OAEP
After:   file key <- wrapped by a key derived from ML-KEM-768
```

The encrypted file itself does not change. 
ML-KEM creates a shared secret, which is used to encrypt the file key.

## Schema
![Database schema](schema.jpeg)

## Stack

- Python, `cryptography` 48 or newer
- FastAPI
- PostgreSQL with raw SQL
- Docker
- pytest

## Planned endpoints

- `GET /files`: list the inventory
- `GET /risks`: files ranked by risk
- `POST /files/{id}/upgrade`: rewrap one file key
- `GET /audit`: upgrade history

## Running it

Setup instructions will be added once the app runs.

## Limitations

- Only upgrades RSA to ML-KEM.
- Cannot protect copies that were stolen before the upgrade.
- Private keys are kept locally for demonstration. A real system would use a key management service.
