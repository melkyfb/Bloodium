"""Deterministic test-only PKI, NOT production keys or trust roots.

Run with Python cryptography to reproduce the constants printed below.
CI uses the committed DER hex and does not need Python cryptography.
"""
from datetime import datetime, timezone
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
UTC=timezone.utc
def date(y):return datetime(y,1,1,tzinfo=UTC)
def subject(cn):return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,cn)])
# Public, fixed seeds, for an offline fixture only; never trusted by the OS.
root_key=Ed25519PrivateKey.from_private_bytes(bytes([17])*32)
leaf_key=Ed25519PrivateKey.from_private_bytes(bytes([34])*32)
root_name=subject("Bloodium TEST ONLY root")
leaf_name=subject("browser-fixture.test")
root=(x509.CertificateBuilder().subject_name(root_name).issuer_name(root_name)
      .public_key(root_key.public_key()).serial_number(1).not_valid_before(date(2020)).not_valid_after(date(2040))
      .add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True)
      .add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,key_encipherment=False,data_encipherment=False,key_agreement=False,key_cert_sign=True,crl_sign=True,encipher_only=None,decipher_only=None),critical=True)
      .sign(root_key,None))
leaf=(x509.CertificateBuilder().subject_name(leaf_name).issuer_name(root_name)
      .public_key(leaf_key.public_key()).serial_number(2).not_valid_before(date(2025)).not_valid_after(date(2030))
      .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
      .add_extension(x509.SubjectAlternativeName([x509.DNSName("browser-fixture.test")]),critical=False)
      .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
      .add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,key_encipherment=False,data_encipherment=False,key_agreement=False,key_cert_sign=False,crl_sign=False,encipher_only=None,decipher_only=None),critical=True)
      .sign(root_key,None))
print('priv const FIXTURE_ROOT:str="'+root.public_bytes(Encoding.DER).hex()+'"')
print('priv const FIXTURE_LEAF:str="'+leaf.public_bytes(Encoding.DER).hex()+'"')
for y in (2024,2027,2031):print(y,int(date(y).timestamp())*10**9)
