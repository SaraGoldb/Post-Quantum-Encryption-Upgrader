"""Make fake bank files with realistic details."""

from datetime import datetime, timedelta, timezone
from random import choice, randint
# get our list of file types, with its years to keep and risk factors
from app.file_types import FILE_TYPES
# makes the AES keys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
# our own functions that lock an AES key
from app.file_keys import lock_with_rsa, upgrade_key
# global variables
from app.settings import Encryption, RSA_KEY_SIZES, MLKEM_KEY_SIZE, AES_KEY_BITS


def make_fake_file():
    # pick a random file type, such as "mortgage"
    file_type = choice(list(FILE_TYPES))

    # add a random number from 10000 to 99999 with file_type to create a name,
    # such as "mortgage_48213.pdf"
    file_name = f'{file_type}_{randint(10000, 99999)}.pdf'

    # a random size in bytes from 50 KB to 5 MB
    file_size = randint(50000, 5000000)

    # a random date within the last 10 years
    now = datetime.now(timezone.utc)
    days_ago = randint(0, 365*10)
    created_at = now - timedelta(days=days_ago, minutes=randint(0, 24 * 60))

    # how many people a leak would affect depends on the file type
    fewest, most = FILE_TYPES[file_type]["customers"]
    customer_count = randint(fewest, most)

    # how long it must stay secret depends on the file type
    # add 'years' to the date it was created
    years = FILE_TYPES[file_type]['years']
    keep_until = created_at + timedelta(days=365*years)

    # every file gets its own AES key
    aes_key = AESGCM.generate_key(bit_length=AES_KEY_BITS)

    # every file starts out locked with RSA
    encryption_type = Encryption.RSA
    key_size = choice(RSA_KEY_SIZES)
    encrypted_key = lock_with_rsa(aes_key, key_size)
    # these stay empty until the file is upgraded
    encapsulated_secret = None
    old_key_size = None
    upgraded_at = None

    # about 20% of files were "already" upgraded
    if randint(1, 10) <= 2:
        # remember the RSA size before it changes
        old_key_size = key_size
        # move the key from RSA to ML-KEM
        encrypted_key, encapsulated_secret = upgrade_key(encrypted_key, key_size)
        encryption_type = Encryption.MLKEM
        key_size = MLKEM_KEY_SIZE
        # ML-KEM only became an official standard in August 2024, so the upgrade date 
        # shouldn't be earlier than a year ago and never earlier than the created date
        upgraded_at = now - timedelta(minutes=randint(0, min(days_ago, 365) * 24 * 60))

    # copy the usual risk factors for this type of file
    risk_factors = list(FILE_TYPES[file_type]["risks"])
    # about 30% of files are also shared outside the bank
    if randint(1, 10) <= 3:
        risk_factors.append("shared_externally")

    # the row for the files table, and the file's risk factors
    return {"file_name": file_name, "file_type": file_type, 
            "file_size": file_size, "encryption_type": encryption_type, 
            "created_at": created_at, "customer_count": customer_count, 
            "keep_until": keep_until, "key_size": key_size, 
            "encrypted_key": encrypted_key, "encapsulated_secret": encapsulated_secret, 
            "upgraded_at": upgraded_at,
            "old_key_size": old_key_size}, risk_factors


# only runs when you run this file directly, not when another file imports it
if __name__ == "__main__":
    # make 5 files and print them
    for i in range(5):
        print("FILE", i+1)
        file, risk = make_fake_file()
        for col, val in file.items():
            # locked keys are long, so only show their size and first 8 bytes
            if isinstance(val, bytes):
                val = f"{len(val)} bytes: {val[:8].hex()}..."
            # show dates like "Mar 05, 2024"
            elif isinstance(val, datetime):
                val = val.strftime("%b %d, %Y")
            # :<21 pads the name with spaces to 21 characters
            print(f"{col:<21}{val}")
        # join turns the list into text, such as "ssn, bday"
        print(f"{'risk_factors':<21}{', '.join(risk)}")
        print()