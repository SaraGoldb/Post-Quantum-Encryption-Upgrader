"""Check that a locked AES key opens as the same key."""

# runs our tests
import pytest
# makes AES keys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
# the functions we're testing
from app.file_keys import lock_with_rsa, open_with_rsa, upgrade_key, lock_with_mlkem, open_with_mlkem
# global variables
from app.settings import AES_KEY_BITS, RSA_KEY_SIZES
# the error AES gives when a lock was tampered with
from cryptography.exceptions import InvalidTag

# test that locking and opening with RSA preserves the AES key
@pytest.mark.parametrize("key_size", RSA_KEY_SIZES)
def test_rsa(key_size):
    # make an AES key to lock
    aes_key = AESGCM.generate_key(bit_length=AES_KEY_BITS)
    # lock it, then open it
    encrypted_key = lock_with_rsa(aes_key, key_size)
    opened_key = open_with_rsa(encrypted_key, key_size)
    # the test fails if this isn't true
    assert aes_key == opened_key

# test that upgrading an RSA-locked key to ML-KEM preserves the AES key
@pytest.mark.parametrize("key_size", RSA_KEY_SIZES)
def test_upgrade(key_size):
    # make an AES key and lock it with RSA
    aes_key = AESGCM.generate_key(bit_length=AES_KEY_BITS)
    rsa_locked = lock_with_rsa(aes_key, key_size)
    # move it to ML-KEM, then open it
    new_key, new_secret = upgrade_key(rsa_locked, key_size)
    opened_key = open_with_mlkem(new_key, new_secret)
    # it should still be the key we started with
    assert aes_key == opened_key

# changing even one bit of an ML-KEM lock must stop it opening
def test_damaged_lock():
    aes_key = AESGCM.generate_key(bit_length=AES_KEY_BITS)
    locked, secret = lock_with_mlkem(aes_key)
    # flip one bit in the last byte
    damaged = locked[:-1] + bytes([locked[-1] ^ 1])
    # passes only if opening it raises this error
    with pytest.raises(InvalidTag):
        open_with_mlkem(damaged, secret)