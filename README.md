# Post-Quantum Encryption Upgrader

Find files protected by quantum-vulnerable RSA encryption, rank them by risk, and upgrade them to quantum-safe ML-KEM encryption.

> Status: in development. This is a learning project that uses fake data and test keys. Do not use it to protect real data.


## Why

- **A large enough quantum computer could break RSA.** Its security relies on the difficulty of factoring huge numbers, which a classical computer cannot solve in a feasible amount of time. However, Shor's algorithm solves the factoring problem quickly on a quantum computer. 
- **ML-KEM is the replacement.** It is a NIST-standardized key encapsulation mechanism based on module lattices which has no known efficient quantum attack.
- **Waiting is risky.** Attackers can copy encrypted data today and decrypt it later, so long-lived sensitive data should move first.


## How it works

| Step | What happens | Example | Built with |
|---|---|---|---|
| **1. List** | Record every file, how it is encrypted, and what private data it contains | `mortgage_48213.pdf` uses RSA and contains a Social Security number | Python, PostgreSQL |
| **2. Rank** | Put the riskiest RSA files first | It scores 11 points and must stay secret until 2054, so it goes near the top | SQL |
| **3. Upgrade** | Protect the file's key with ML-KEM instead of RSA | Its key is now protected by ML-KEM-768 | FastAPI, `cryptography` |
| **4. Track** | Record when each file was upgraded, and measure progress | Upgraded on 2026-12-28 | SQL |


### Why ML-KEM is safer

ML-KEM is not safer because its key size is bigger. It is safer because it uses a **different kind of math**, which quantum computers are not known to solve efficiently.

| Key | Public key size | Safe from quantum computers? |
|---|---|---|
| RSA-2048 | 2,048 bits | No |
| RSA-16384 | 16,384 bits | No, even though it is bigger |
| ML-KEM-768 | 9,472 bits | Yes, as far as is known |

Key sizes are only worth comparing within the same encryption type. An ML-KEM-768 public key is 768 numbers of 12 bits each, plus a 256-bit random seed: 768 x 12 + 256 = 9,472 bits ([FIPS 203](https://csrc.nist.gov/pubs/fips/203/final)).


## Schema
![Database schema](schema.jpeg)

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


## Stack

- Python, `cryptography` 48 or newer
- FastAPI
- PostgreSQL with raw SQL
- Docker
- pytest
- Streamlit for the web page


## Progress

- [x] Try out AES, RSA and ML-KEM (`crypto_demo.py`)
- [x] Design the database (`schema.sql`)
- [x] Add departments, file types and risk factors (`seed.sql`)
- [x] Generate 5,000 fake files (`generate_files.py`, `load_files.py`)
- [x] Rank files by risk with SQL (`rank_files.sql`)
- [x] Track upgrade progress with SQL (`progress.sql`)
- [x] Show the riskiest files and upgrade progress through an API (`api.py`)
- [x] Create the bank's 5 master keys (`make_keys.py`)
- [x] Give every file its own AES key, locked with RSA or ML-KEM (`file_keys.py`)
- [x] Switch a key from RSA to ML-KEM (`file_keys.py`)
- [x] List files and upgrade them through the API (`api.py`)
- [x] Web page to browse files, upgrade them and see progress (`dashboard.py`)
- [x] Keep a history of every upgrade (`audit.sql`)
- [ ] Show the encryption happening on the web page
- [ ] Add Docker and tests


## Endpoints

- `GET /files`: list all files, 20 per page
- `GET /progress`: percent of files upgraded in each department
- `GET /riskiest-files`: files most in need of an upgrade, highest risk first (10 by default)
- `POST /files/{id}/upgrade`: upgrade one file key from RSA to ML-KEM
- `GET /files/{id}`: details of one file
- `GET /audit`: upgrade history, newest first, 20 per page


## Running it

You need Python 3.12 or newer and a PostgreSQL database. A free [Supabase](https://supabase.com) project works.

1. **Get the code and install the packages:**

   ```
   git clone https://github.com/SaraGoldb/Post-Quantum-Encryption-Upgrader.git
   cd Post-Quantum-Encryption-Upgrader
   pip install -r requirements.txt
   ```

2. **Create the tables:** in your database, run `schema.sql`, then `seed.sql`.

3. **Add your database address:** create a file named `.env` with this line:

   ```
   DATABASE_URL=postgresql://user:password@host:5432/postgres
   ```

4. **Create the master keys.** You only need to do this once.

   ```
   python make_keys.py
   ```

5. **Load 5,000 fake files.** This deletes any files already in the tables.

   ```
   python load_files.py
   ```

6. **Start the API:**

   ```
   fastapi dev api.py
   ```

   Then open http://127.0.0.1:8000/docs to try it.

7. **Open the web page:** keep the API running, and in a second terminal run:

   ```
   streamlit run dashboard.py --server.address localhost
   ```

To see only the encryption demo, which needs no database, run `python crypto_demo.py`.


## Limitations

- Only upgrades RSA to ML-KEM. Future versions could also upgrade elliptic curve encryption to ML-KEM and digital signatures to ML-DSA, which quantum computers could break too.
- Cannot protect copies that were stolen before the upgrade.
- Private keys are kept locally for demonstration. A real system would use a key management service.