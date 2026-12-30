"""Demo: protect a message with AES, and its key with RSA and ML-KEM."""

# access computer's secure random generator
import os
# import AES from cryptography; The GCM version detects tampering
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
# import RSA for key protection
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes
# import ML-KEM for quantum-safe key encapsulation
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey


##########################
##  AES Key Generation  ##
##########################

# generate a random secret key; 256 bits is the quantum-safe size.
key = AESGCM.generate_key(bit_length=256)
# generate 12 random bytes to mix in with the secret key
# so that encrypting the same message twice gives different results
nonce = os.urandom(12)
# creates an object that holds your key and can encrypt and decrypt with it.
aes = AESGCM(key)

# encrypt a message using my key (stored in aes) and nonce
# printing should give you gibberish
# the b makes it bytes, and None means no extra data to attach
msg = b"hello world"
encrypted_msg = aes.encrypt(nonce, msg, None)
print("Encrypted message:", encrypted_msg)

# decrypt the message back to original
decrypted_msg = aes.decrypt(nonce, encrypted_msg, None)
print("Decrypted message:", decrypted_msg)


##########################
##    RSA Encryption    ##
##########################

# Next, protect the AES key with RSA (not quantum-safe)
rsa_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

# get the matching public key from the private key
rsa_public_key = rsa_private_key.public_key()

# encrypt the AES key with the RSA public key
encrypted_key = rsa_public_key.encrypt(
    key,
    padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None
    )
)

# decrypt the AES key with the RSA private key
decrypted_key = rsa_private_key.decrypt(
    encrypted_key,
    padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None
    )
)
print("RSA decrypted key matches the original key:", decrypted_key == key)


############################
##  ML-KEM Encapsulation  ##
############################

# Use ML-KEM to share a new AES key (quantum-safe)
# receiver makes a private key that stays secret...
mlkem_private_key = MLKEM768PrivateKey.generate()
# and a public key that is safe to share with others
mlkem_public_key = mlkem_private_key.public_key()

# sender uses the public key to encapsulate a new random secret key, plus a sealed copy to send
shared_secret, encapsulated_secret = mlkem_public_key.encapsulate()
# receiver decapsulates the sealed copy with the private key to get the shared secret key
recovered_secret = mlkem_private_key.decapsulate(encapsulated_secret)

# check that both sides have the same secret key, should print True
print("MLKEM secret keys match:", shared_secret == recovered_secret)

# sender makes a new nonce and encrypts the message with the shared secret key
mlkem_nonce = os.urandom(12)
sender_aes = AESGCM(shared_secret)
MLKEM_encrypted_msg = sender_aes.encrypt(mlkem_nonce, msg, None)
print("MLKEM Encrypted message:", MLKEM_encrypted_msg)

# receiver decrypts the message with the recovered secret key
receiver_aes = AESGCM(recovered_secret)
MLKEM_decrypted_msg = receiver_aes.decrypt(mlkem_nonce, MLKEM_encrypted_msg, None)
print("MLKEM Decrypted message:", MLKEM_decrypted_msg)

# check that the receiver got the original message, should print True
print("Sender and Receiver messages match:", MLKEM_decrypted_msg == msg)