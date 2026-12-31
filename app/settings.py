"""Settings that more than one file uses, so they only need to change here."""

# lets us list a fixed set of choices
from enum import StrEnum
# lets us point to folders and files
from pathlib import Path

# the two kinds of encryption, spelled the way the database stores them
class Encryption(StrEnum):
    RSA = "RSA"
    MLKEM = "ML-KEM"

# where the master keys are saved
KEYS_FOLDER = Path("keys")

# what each key is called; .format puts the size in place of {}
RSA_KEY_NAME = "rsa_{}"
MLKEM_KEY_NAME = "mlkem_768"

# how long each file's AES key is; 256 bits is quantum-safe
AES_KEY_BITS = 256

# how many rows to show on each page
PAGE_SIZE = 20

# how many files to show in the riskiest files list
RISKIEST_COUNT = 100

# RSA public key sizes, in bits
RSA_KEY_SIZES = [1024, 2048, 3072, 4096]

# ML-KEM-768 public key size, in bits: 768 numbers × 12 bits + 256 bits = 9,472 bits
MLKEM_KEY_SIZE = 9472