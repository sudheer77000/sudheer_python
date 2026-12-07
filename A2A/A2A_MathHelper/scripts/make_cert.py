# =============================================================================
# scripts/make_cert.py
# =============================================================================
# Creates local HTTPS certificates so the agent can use HTTP/2.
#
# Why? HTTP/2 is normally used only over HTTPS (TLS). During the TLS handshake
# client and server agree on "h2" (HTTP/2) using ALPN.
#
# It creates (in the certs/ folder):
#   ca.pem             -> our own tiny "Certificate Authority" (CA). Clients trust THIS.
#   ca-key.pem         -> CA private key (keep secret)
#   localhost.pem      -> server certificate for localhost, signed by the CA
#   localhost-key.pem  -> server private key (keep secret)
#
# Run once:   python scripts/make_cert.py
#
# For LOCAL LEARNING ONLY. Real servers use certificates from a real CA
# (e.g. Let's Encrypt). The certs/ folder is in .gitignore.
# =============================================================================

import datetime as dt
import ipaddress
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

CERT_DIR = Path(__file__).resolve().parent.parent / "certs"


def _write_key(key, path: Path) -> None:
    path.write_bytes(key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ))


def _write_cert(cert, path: Path) -> None:
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))


def main() -> None:
    CERT_DIR.mkdir(exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)

    # ---- 1. The local CA (signs the server certificate) ----------------------
    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "A2A MathHelper Local CA")])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)                       # self-signed
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.KeyUsage(
            digital_signature=True, key_cert_sign=True, crl_sign=True,
            content_commitment=False, key_encipherment=False, data_encipherment=False,
            key_agreement=False, encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    # ---- 2. The server certificate for localhost ------------------------------
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")]))
        .issuer_name(ca_name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=397))
        # The names this certificate is valid for
        .add_extension(x509.SubjectAlternativeName([
            x509.DNSName("localhost"),
            x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
            x509.IPAddress(ipaddress.ip_address("::1")),
        ]), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.KeyUsage(
            digital_signature=True, key_cert_sign=False, crl_sign=False,
            content_commitment=False, key_encipherment=False, data_encipherment=False,
            key_agreement=False, encipher_only=False, decipher_only=False), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),
                       critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    _write_cert(ca_cert, CERT_DIR / "ca.pem")
    _write_key(ca_key, CERT_DIR / "ca-key.pem")
    _write_cert(cert, CERT_DIR / "localhost.pem")
    _write_key(key, CERT_DIR / "localhost-key.pem")

    print(f"✅ Certificates created in {CERT_DIR}")
    print("   ca.pem             (clients trust this)")
    print("   localhost.pem      (server certificate)")
    print("   localhost-key.pem  (server private key)")


if __name__ == "__main__":
    main()
