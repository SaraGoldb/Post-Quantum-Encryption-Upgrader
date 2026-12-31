![QuantumSafe: moving a bank's files from RSA to quantum-safe ML-KEM](docs/header.png)

Find files protected by quantum-vulnerable RSA encryption, rank them by risk, and upgrade them to quantum-safe ML-KEM encryption.


## Why

- **A large enough quantum computer could break RSA.** Its security relies on the difficulty of factoring huge numbers, which a classical computer cannot solve in a feasible amount of time. However, Shor's algorithm solves the factoring problem quickly on a quantum computer. 
- **ML-KEM is the replacement.** It is a NIST-standardized key encapsulation mechanism based on module lattices which has no known efficient quantum attack.
- **Waiting is risky.** Attackers can copy encrypted data today and decrypt it later, so long-lived sensitive data should move first.


### Why ML-KEM is safer

ML-KEM is not safer because its key size is bigger. It is safer because it uses a **different kind of math**, which quantum computers are not known to solve efficiently.

| Key | Public key size | Safe from quantum computers? |
|---|---|---|
| RSA-2048 | 2,048 bits | No |
| RSA-16384 | 16,384 bits | No, even though it is bigger |
| ML-KEM-768 | 9,472 bits | Yes, as far as is known |

Key sizes are only worth comparing within the same encryption type. An ML-KEM-768 public key is 768 numbers of 12 bits each, plus a 256-bit random seed: 768 x 12 + 256 = 9,472 bits ([FIPS 203](https://csrc.nist.gov/pubs/fips/203/final)).


## How it works

| Step | What happens | Example | Built with |
|---|---|---|---|
| **1. List** | Record every file, how it is encrypted, and what private data it contains | `mortgage_48213.pdf` uses RSA and contains a Social Security number | Python, PostgreSQL |
| **2. Rank** | Put the riskiest RSA files first | It scores 11 risk points and must stay secret until 2054, so it goes near the top | SQL |
| **3. Upgrade** | Protect the file's key with ML-KEM instead of RSA | Its key is now protected by ML-KEM-768 | FastAPI, `cryptography` |
| **4. Track** | Record when each file was upgraded, and measure progress | Upgraded on 2026-12-28 | SQL |


## Schema
![Database schema](docs/schema.jpeg)

- `files`: one row per file, with its encryption type and the date it must stay secret until.
- `file_types` and `departments`: what kind of file it is, and which team owns it.
- `risk_factors`: each risk factor and its points.
- `file_risk_factors`: which risk factors each file has. This is a junction table, because a file can have many factors and a factor can apply to many files.
- `upgrades`: one row per upgrade, with the old key size and when it happened.


## Risk score

Each file has risk factors, such as containing a Social Security number or biometric data. Each factor is worth 0 to 5 points, and a file's risk score is the sum of its points. The score is calculated with SQL instead of being stored, so it always stays up to date with the file's current risk factors.

| Risk factor | Points | Why |
|---|---|---|
| `ssn` | 5 | Sensitive by itself, and very hard to change |
| `biometric` | 5 | Sensitive by itself, and can never be changed |
| `govt_id` | 4 | Sensitive by itself, and hard to replace |
| `bank_acct_num` | 3 | Sensitive by itself, but can be replaced |
| `cc` | 3 | Sensitive by itself, but can be replaced |
| `bday` | 2 | Sensitive only when combined with other data, but can never be changed |
| `shared_externally` | 2 | Not personal data, but more copies give attackers more chances |
| `contact_info` | 1 | Sensitive only when combined with other data, and can be changed |

How long the harm lasts matters here, because stolen files may only be decrypted years from now. A stolen credit card will have expired by then, but a fingerprint will not.

There is no official point scale, so the reasoning for the scores is based on:

- [DHS Handbook for Safeguarding Sensitive PII](https://dhs.gov/sites/default/files/2024-09/17_1204_priv_handbooksafeguardingsensitivepii.pdf), page 6: which data is sensitive by itself, and which only in combination.
- [NIST SP 800-122](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-122.pdf), section 3.2: how to judge the impact of a leak, including the type of data and the number of people affected.

Files that affect more customers get extra points: 1 for 100 or more, 2 for 1,000, 3 for 10,000, and 4 for 50,000. 
Ties go to the file that must stay secret the longest. 
Files that no longer need to stay secret are left out.


## Folders
 
| Folder | What is in it |
|---|---|
| `app/` | The API, the web page, the key functions and the shared settings |
| `scripts/` | One-off jobs: make the keys, load the fake files, and the encryption demo |
| `sql/` | The tables, the seed data and the queries |
| `tests/` | Automatic tests for the encryption, the API and the SQL |
| `docs/` | The pictures in this README |


## Endpoints
 
- `GET /files`: list all files, 20 per page, with optional filters for encryption type and file type
- `GET /progress`: percent of files upgraded in each department
- `GET /riskiest-files`: the 100 files most in need of an upgrade, highest risk first, 20 per page
- `POST /files/{id}/upgrade`: upgrade one file key from RSA to ML-KEM
- `GET /files/{id}`: details of one file
- `GET /audit`: upgrade history, newest first, 20 per page


## Stack

- Python, `cryptography` 48 or newer
- FastAPI
- PostgreSQL with raw SQL
- Docker
- pytest
- Streamlit for the web page


## Progress
 
- [x] Try out AES, RSA and ML-KEM (`scripts/crypto_demo.py`)
- [x] Design the database (`sql/schema.sql`)
- [x] Add departments, file types and risk factors (`sql/seed.sql`)
- [x] Generate 5,000 fake files (`scripts/generate_files.py`, `scripts/load_files.py`)
- [x] Rank files by risk with SQL (`sql/rank_files.sql`)
- [x] Track upgrade progress with SQL (`sql/progress.sql`)
- [x] Show the riskiest files and upgrade progress through an API (`app/api.py`)
- [x] Create the bank's 5 master keys (`scripts/make_keys.py`)
- [x] Give every file its own AES key, locked with RSA or ML-KEM (`app/file_keys.py`)
- [x] Switch a key from RSA to ML-KEM (`app/file_keys.py`)
- [x] List files and upgrade them through the API (`app/api.py`)
- [x] Web page to browse files, upgrade them and see progress (`app/dashboard.py`)
- [x] Keep a history of every upgrade (`sql/audit.sql`)
- [x] Run everything with Docker (`Dockerfile`, `compose.yaml`)
- [x] Add tests


## Running it
 
You need [Docker](https://docs.docker.com/get-started/get-docker/) and a PostgreSQL database. A free [Supabase](https://supabase.com) project works.

1. **Get the code.** Run the commands below from the project's top folder.

   ```
   git clone https://github.com/SaraGoldb/QuantumSafe.git
   cd QuantumSafe
   ```

2. **Create the tables:** in your database, run `sql/schema.sql`, then `sql/seed.sql`.

3. **Add your database address:** create a file named `.env` with this line:

   ```
   DATABASE_URL=postgresql://user:password@host:5432/postgres
   ```

4. **Create the master keys.** You only need to do this once.

   ```
   docker compose run --rm api python -m scripts.make_keys
   ```

5. **Load 5,000 fake files.** This deletes any files already in the tables.

   ```
   docker compose run --rm api python -m scripts.load_files
   ```

6. **Start the API and the web page:**

   ```
   docker compose up --build
   ```

   Then open http://localhost:8501 for the web page, or http://localhost:8000/docs to try the API. Press Ctrl+C to stop.

### Without Docker

You need Python 3.12 or newer. Follow the steps above, with these changes:

- After step 1, run `pip install -r requirements.txt`.
- In steps 4 and 5, leave out `docker compose run --rm api`.
- In step 6, run these in two terminals:

  ```
  fastapi dev app/api.py
  python -m streamlit run app/dashboard.py --server.address localhost
  ```

To see only the encryption demo, which needs no database, run `python -m scripts.crypto_demo`.

### Tests

The tests use their own throwaway database, so they never touch yours. They need Docker and the master keys (step 4).

```
pip install -r requirements.txt
docker compose up -d test-db
python -m pytest
```

## Limitations

- Only upgrades RSA to ML-KEM. Future versions could also upgrade elliptic curve encryption to ML-KEM and digital signatures to ML-DSA, which quantum computers could break too.
- Cannot protect copies that were stolen before the upgrade.
- Private keys are kept locally for demonstration. A real system would use a key management service.