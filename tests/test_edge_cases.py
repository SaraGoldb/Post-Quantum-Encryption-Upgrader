"""Check unusual situations: two upgrades at once, failures, limits and ties."""

# lets us wait a moment
import time
# lets us send two requests at the same time
from concurrent.futures import ThreadPoolExecutor
# lets us count days
from datetime import timedelta
# runs our tests
import pytest
# makes AES keys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
# our lock functions
from app.file_keys import lock_with_rsa, open_with_rsa, lock_with_mlkem
# global variables
from app.settings import AES_KEY_BITS

# two people clicking Upgrade together must upgrade only once
def test_upgrade_race(client, database, rsa_file):
    file_id = rsa_file[0]
    url = f"/files/{file_id}/upgrade"
    with ThreadPoolExecutor() as threads:
        # hold the file's row, so both requests have to wait at the same spot
        with database.transaction():
            database.execute("select id from files where id = %s for update", (file_id,))
            requests = [threads.submit(client.post, url) for _ in range(2)]
            # give both time to reach the database
            time.sleep(1)
        # leaving the block lets them go
        messages = [request.result().json()["message"] for request in requests]
    # one did the upgrade, and the other was told it was already done
    assert messages.count("This file was already upgraded") == 1
    assert len(database.execute("select * from upgrades").fetchall()) == 1

# if the lock can't be opened, nothing is changed
def test_failed_upgrade_changes_nothing(client, database, add_file):
    file_id = add_file(encrypted_key=b"broken")
    with pytest.raises(ValueError):
        client.post(f"/files/{file_id}/upgrade")
    file = database.execute("select * from files where id = %s", (file_id,)).fetchone()
    assert file["encryption_type"] == "RSA"
    assert database.execute("select * from upgrades").fetchall() == []

# upgrading changes data, so just visiting the address must not do it
def test_upgrade_needs_post(client):
    assert client.get("/files/1/upgrade").status_code == 405

# a key locked with one RSA size can't be opened with another
def test_wrong_rsa_key():
    locked = lock_with_rsa(AESGCM.generate_key(bit_length=AES_KEY_BITS), 2048)
    with pytest.raises(ValueError):
        open_with_rsa(locked, 3072)

# locking the same key twice gives different results, so copies can't be matched
def test_mlkem_lock_is_random():
    aes_key = AESGCM.generate_key(bit_length=AES_KEY_BITS)
    assert lock_with_mlkem(aes_key) != lock_with_mlkem(aes_key)

# every list is empty, not broken, when there's no data
@pytest.mark.parametrize("path", ["/files", "/riskiest-files", "/audit", "/progress", "/files?page=999"])
def test_empty_lists(client, database, path):
    answer = client.get(path)
    assert answer.status_code == 200
    assert answer.json() == []

# a file that must stay secret only until today is no longer ranked
def test_expires_today(client, database, add_file):
    # ask the database for its date, since its time zone may differ from ours
    today = database.execute("select current_date as day").fetchone()["day"]
    add_file(["ssn"], keep_until=today)
    tomorrow = add_file(["ssn"], keep_until=today + timedelta(days=1))
    assert [row["id"] for row in client.get("/riskiest-files").json()] == [tomorrow]

# with equal scores, the longest secret goes first, then the lowest id
def test_ranking_ties(client, database, add_file):
    today = database.execute("select current_date as day").fetchone()["day"]
    soon = add_file(["ssn"], keep_until=today + timedelta(days=10))
    later_1 = add_file(["ssn"], keep_until=today + timedelta(days=20))
    later_2 = add_file(["ssn"], keep_until=today + timedelta(days=20))
    assert [row["id"] for row in client.get("/riskiest-files").json()] == [later_1, later_2, soon]

# the list never goes past the riskiest count
def test_riskiest_limit(client, add_file, monkeypatch):
    # pretend the limit is 2, so we don't need 101 files
    monkeypatch.setattr("app.api.RISKIEST_COUNT", 2)
    for _ in range(3):
        add_file(["ssn"])
    rows = client.get("/riskiest-files").json()
    assert len(rows) == 2
    assert rows[0]["total"] == 2

# percentages are rounded to 1 decimal
def test_progress_rounding(client, add_file):
    add_file()
    add_file()
    add_file(encryption_type="ML-KEM")
    assert client.get("/progress").json()[0]["percent_upgraded"] == 33.3

# absurdly big numbers are refused politely, not with a crash
@pytest.mark.parametrize("path", ["/files?page=99999999999999999999", "/files/99999999999999999999"])
def test_huge_numbers(client, database, path):
    assert client.get(path).status_code < 500