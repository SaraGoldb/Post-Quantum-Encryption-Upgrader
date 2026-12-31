"""Check the lists: ranking, progress, pages, filters, history and file details."""

# lets us make dates relative to today
from datetime import date, timedelta
# runs our tests
import pytest
# global variables
from app.settings import Encryption, PAGE_SIZE

# asks the API for a list and gives back its rows
def get_rows(client, path):
    answer = client.get(path)
    assert answer.status_code == 200
    return answer.json()

# the riskiest come first; ML-KEM files and expired files are left out
def test_ranking(client, add_file):
    low = add_file(["contact_info"])
    # ssn 5 + cc 3, plus 2 for 1,000 customers
    high = add_file(["ssn", "cc"], customer_count=1000)
    add_file(["ssn"], encryption_type=Encryption.MLKEM)
    add_file(["ssn"], keep_until=date.today() - timedelta(days=1))
    rows = get_rows(client, "/riskiest-files")
    assert [row["id"] for row in rows] == [high, low]
    assert rows[0]["risk_score"] == 10

# extra points start exactly at each customer count
@pytest.mark.parametrize("customers, extra", [
    (99, 0), (100, 1), (1000, 2), (10000, 3), (50000, 4),
])
def test_customer_points(client, add_file, customers, extra):
    add_file(["ssn"], customer_count=customers)
    # ssn is worth 5
    assert get_rows(client, "/riskiest-files")[0]["risk_score"] == 5 + extra

# one of two loan files upgraded is 50 percent
def test_progress(client, add_file):
    add_file()
    add_file(encryption_type=Encryption.MLKEM)
    assert get_rows(client, "/progress") == [
        {"department": "loans", "total": 2, "upgraded": 1, "percent_upgraded": 50.0}
    ]

# one file more than a page puts 1 file on page 2
def test_pages(client, add_file):
    ids = [add_file() for _ in range(PAGE_SIZE + 1)]
    first = get_rows(client, "/files")
    second = get_rows(client, "/files?page=2")
    # no file is missing or shown twice
    assert [row["id"] for row in first + second] == ids
    assert len(second) == 1
    assert second[0]["total"] == len(ids)

# each filter keeps only the matching file
def test_filters(client, add_file):
    mortgage = add_file()
    flyer = add_file(file_type="flyer", encryption_type=Encryption.MLKEM)
    assert [row["id"] for row in get_rows(client, "/files?file_type=mortgage")] == [mortgage]
    assert [row["id"] for row in get_rows(client, "/files?encryption_type=ML-KEM")] == [flyer]

# an upgrade shows up in the history
def test_history(client, rsa_file):
    file_id, aes_key, key_size = rsa_file
    client.post(f"/files/{file_id}/upgrade")
    rows = get_rows(client, "/audit")
    assert [(row["file_id"], row["old_key_size"]) for row in rows] == [(file_id, key_size)]

# file details never include the locked key
def test_details_hide_keys(client, add_file):
    file = get_rows(client, f"/files/{add_file()}")
    assert "encrypted_key" not in file
    assert "encapsulated_secret" not in file