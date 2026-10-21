"""Export the Windows trust store (ROOT + CA) to a PEM bundle.

Why: Avast/AVG Web Shield re-signs HTTPS with its own root ("AVG Web/Mail Shield Root"),
which is in the Windows store but not in certifi/OpenSSL defaults, so pip/huggingface_hub
fail with CERTIFICATE_VERIFY_FAILED. Pointing SSL_CERT_FILE at this bundle keeps full
certificate verification (no --trusted-host, no verify=False). Antivirus is left untouched.
Usage: py -3.11 make_ca_bundle.py <out.pem>
"""
import ssl
import sys

out = sys.argv[1]
seen = set()
with open(out, "w", encoding="ascii") as f:
    for store in ("ROOT", "CA"):
        for der, enc, trust in ssl.enum_certificates(store):
            if enc != "x509_asn" or der in seen:
                continue
            seen.add(der)
            f.write(ssl.DER_cert_to_PEM_cert(der))
print(f"wrote {len(seen)} certs to {out}")
