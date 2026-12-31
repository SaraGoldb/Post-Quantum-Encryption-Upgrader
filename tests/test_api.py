"""Check the API's answers to requests that should be refused."""

# runs our tests
import pytest

# values the API shouldn't accept: page 0, unknown types, and a text ID; 422 means "that value isn't allowed"
@pytest.mark.parametrize("path", [
    "/files?page=0",
    "/riskiest-files?page=0",
    "/audit?page=0",
    "/files?encryption_type=AES",
    "/files?file_type=pizza",
    "/files/abc",
])
def test_bad_input(client, path):
    assert client.get(path).status_code == 422

# a file that doesn't exist should give a clear "not found"; 404 means "not found"
def test_missing_file(client, monkeypatch):
    # pretend the database found no rows
    monkeypatch.setattr("app.api.run_query", lambda file_name, params: [])
    # ask for any file
    answer = client.get("/files/7")
    assert answer.status_code == 404