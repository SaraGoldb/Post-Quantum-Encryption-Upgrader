"""Lock and open each file's AES key, using RSA or ML-KEM."""

# makes random bytes
import os
# locks and opens things with AES
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
# turns saved text back into a key
from cryptography.hazmat.primitives import serialization
# used by the padding below
from cryptography.hazmat.primitives import hashes
# mixes in randomness before RSA locks something
from cryptography.hazmat.primitives.asymmetric import padding
# remembers a function's answers, so it doesn't repeat slow work
from functools import cache
# global variable
from app.settings import RSA_KEY_SIZES, KEYS_FOLDER, RSA_KEY_NAME, MLKEM_KEY_NAME, AES_KEY_BITS

# the random bytes that go in front of an ML-KEM lock
NONCE_BYTES = 12

##########################
##  Master Key Loading  ##
##########################

# read one saved key; name is something like "rsa_2048"
@cache
def load_key(name):
    # get the text from the file, such as keys/rsa_2048.pem
    pem = (KEYS_FOLDER / f'{name}.pem').read_bytes()
    # turn the text back into a key
    return serialization.load_pem_private_key(pem, password=None)


##########################
##    RSA Encryption    ##
##########################

# the same padding settings as in crypto_demo.py
RSA_PADDING = padding.OAEP(
    mgf=padding.MGF1(algorithm=hashes.SHA256()),
    algorithm=hashes.SHA256(),
    label=None,
)

# lock an AES key with RSA; key_size is 1024, 2048, 3072 or 4096
def lock_with_rsa(aes_key, key_size):
    # get the master key, such as "rsa_2048"
    private_key = load_key(RSA_KEY_NAME.format(key_size))
    # locking uses the public key
    public_key = private_key.public_key()
    # lock the AES key
    return public_key.encrypt(aes_key, RSA_PADDING)

# open an AES key that was locked with RSA
def open_with_rsa(encrypted_key, key_size):
    # get the same master key that locked it
    private_key = load_key(RSA_KEY_NAME.format(key_size))
    # open it with the private key
    return private_key.decrypt(encrypted_key, RSA_PADDING)


############################
##  ML-KEM Encapsulation  ##
############################

# lock an AES key with ML-KEM
def lock_with_mlkem(aes_key):
    # get the public key of the ML-KEM master key
    public_key = load_key(MLKEM_KEY_NAME).public_key()
    # make a new shared secret, plus a sealed copy of it
    shared_secret, encapsulated_secret = public_key.encapsulate()
    # lock the AES key with the shared secret
    nonce = os.urandom(NONCE_BYTES)
    locked = AESGCM(shared_secret).encrypt(nonce, aes_key, None)
    # put the nonce in front, because we need it to open the lock later
    return nonce + locked, encapsulated_secret

# open an AES key that was locked with ML-KEM
def open_with_mlkem(encrypted_key, encapsulated_secret):
    # get the ML-KEM master key
    private_key = load_key(MLKEM_KEY_NAME)
    # open the sealed copy to get the shared secret back
    recovered_secret = private_key.decapsulate(encapsulated_secret)
    # split the nonce from the locked key
    nonce = encrypted_key[0:NONCE_BYTES]
    locked = encrypted_key[NONCE_BYTES:]
    # open the AES key with the shared secret
    return AESGCM(recovered_secret).decrypt(nonce, locked, None)


#############################
##  Upgrade RSA to ML-KEM  ##
#############################

# move an AES key from an RSA lock to an ML-KEM lock
def upgrade_key(encrypted_key, key_size):
    # open the old RSA lock
    aes_key = open_with_rsa(encrypted_key, key_size)
    # lock the same AES key with ML-KEM
    new_key, new_secret = lock_with_mlkem(aes_key)
    # make sure the new lock opens the same key, before the old one is replaced
    if open_with_mlkem(new_key, new_secret) != aes_key:
        raise ValueError("The new ML-KEM lock doesn't open the file's key")
    return new_key, new_secret



# self-check: only runs when you run this file directly
if __name__ == "__main__":
    # make one AES key to test with
    aes_key = AESGCM.generate_key(bit_length=AES_KEY_BITS)

    # check every RSA size
    for key_size in RSA_KEY_SIZES:
        encrypted_key = lock_with_rsa(aes_key, key_size)
        opened_key = open_with_rsa(encrypted_key, key_size)
        print(f"RSA-{key_size} works:", opened_key == aes_key)

    # check ML-KEM
    encrypted_key, encapsulated_secret = lock_with_mlkem(aes_key)
    opened_key = open_with_mlkem(encrypted_key, encapsulated_secret)
    print("ML-KEM works:  ", opened_key == aes_key)

    # check that an upgraded key is still the same AES key
    key_size = 2048
    rsa_locked = lock_with_rsa(aes_key, key_size)
    new_key, new_secret = upgrade_key(rsa_locked, key_size)
    print("Upgrade works: ", open_with_mlkem(new_key, new_secret) == aes_key)