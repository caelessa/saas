from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
import base64
k=ec.generate_private_key(ec.SECP256R1())
enc=lambda b:base64.urlsafe_b64encode(b).decode().rstrip('=')
print('VAPID_PRIVATE_KEY='+enc(k.private_numbers().private_value.to_bytes(32,'big')))
print('VAPID_PUBLIC_KEY='+enc(k.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)))
