"""Settings that more than one file uses, so they only need to change here."""

# how many rows to show on each page
PAGE_SIZE = 20

# RSA public key sizes, in bits
RSA_KEY_SIZES = [1024, 2048, 3072, 4096]

# ML-KEM-768 public key size, in bits: 768 numbers × 12 bits + 256 bits = 9,472 bits
MLKEM_KEY_SIZE = 9472