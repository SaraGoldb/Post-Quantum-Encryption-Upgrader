"""Make the bank's RSA and ML-KEM private keys and save them in the keys folder. Run once."""

# turns keys into text we can save
from cryptography.hazmat.primitives import serialization
# makes the RSA and ML-KEM keys
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
# global variable
from app.settings import RSA_KEY_SIZES, KEYS_FOLDER, RSA_KEY_NAME, MLKEM_KEY_NAME


def save_key(private_key, name):
    # turn the key into PEM text; a real bank would also lock it with a password
    pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    # save it, such as keys/rsa_2048.pem; "xb" stops with an error if it exists, so we never overwrite old keys
    with open(KEYS_FOLDER / f"{name}.pem", "xb") as file:
        file.write(pem)


# make the folder, unless it's already there
KEYS_FOLDER.mkdir(exist_ok=True)

# make and save one RSA key of each size
for key_size in RSA_KEY_SIZES:
    rsa_private_key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
    save_key(rsa_private_key, RSA_KEY_NAME.format(key_size))

# make and save one ML-KEM key
mlkem_private_key = MLKEM768PrivateKey.generate()
save_key(mlkem_private_key, MLKEM_KEY_NAME)

print("Saved 5 keys")