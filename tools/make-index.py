#!/usr/bin/env python3
"""Build and sign a Zoba package source index.

    ./make-index.py --packages source --base http://127.0.0.1:8099 --key ~/.zoba-source/key.pem

Scans every `*.zoba` file in the packages folder (one package file per package),
reads its `package.toml`, and writes `index.json` plus `index.json.sig` beside
them. `files[].url` is absolute: `<base>/<file name>`.

Only the fields the core reads are written; unknown ones are left out on
purpose. The signature covers the exact bytes written, and `index.json.sig` is
`{"key": "<public key id>", "signature": "<base64>"}`; the id is the first
sixteen hex digits of the SHA-256 of the raw Ed25519 public key — the same id
the core's trusted key table lists.
"""

import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import tarfile
import io
import pathlib


def manifest_of(package: pathlib.Path) -> str:
    # A `.zoba` is a zstd-compressed tar with the package folder at its root, so
    # the manifest sits at `<id>/package.toml`. bsdtar reads that container
    # without unpacking; its member pattern picks the one manifest.
    raw = subprocess.run(
        ["bsdtar", "-xOf", str(package), "*/package.toml"],
        capture_output=True, check=True).stdout
    return raw.decode("utf-8")


def field(text: str, name: str) -> str | None:
    found = re.search(r'^\s*' + name + r'\s*=\s*"([^"]*)"', text, re.MULTILINE)
    return found.group(1) if found else None


def table_field(text: str, table: str, name: str) -> str | None:
    section = re.search(r"^\[" + table + r"\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    if not section:
        return None
    found = re.search(r'^\s*' + name + r'\s*=\s*"([^"]*)"', section.group(1), re.MULTILINE)
    return found.group(1) if found else None


def key_id(key: pathlib.Path) -> str:
    der = subprocess.run(["openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER"],
                         capture_output=True, check=True).stdout
    return hashlib.sha256(der[-32:]).hexdigest()[:16]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", default="source", type=pathlib.Path)
    parser.add_argument("--base", required=True, help="URL the package files are served from")
    parser.add_argument("--key", required=True, type=pathlib.Path, help="Ed25519 private key (PEM)")
    parser.add_argument("--out", default=None, type=pathlib.Path)
    args = parser.parse_args()
    out = args.out or args.packages
    out.mkdir(parents=True, exist_ok=True)
    base = args.base.rstrip("/")

    entries = []
    for package in sorted(args.packages.glob("*.zoba")):
        text = manifest_of(package)
        package_id = field(text, "id")
        version = field(text, "version")
        if not package_id or not version:
            print(f"skipping {package.name}: no id or version in its manifest", file=sys.stderr)
            continue
        body = package.read_bytes()
        entries.append({
            "id": package_id,
            "version": version,
            "name": {"en": table_field(text, "package", "name") or field(text, "name") or package_id},
            "summary": {"en": table_field(text, "package", "summary") or field(text, "summary") or ""},
            "kind": "bundle",
            "official": True,
            "files": [{
                "target": None,
                "url": f"{base}/{package.name}",
                "sha256": hashlib.sha256(body).hexdigest(),
                "size": len(body),
            }],
        })

    index = {
        "version": 1,
        "generated": subprocess.run(["date", "-u", "+%Y-%m-%dT%H:%M:%SZ"],
                                    capture_output=True, check=True).stdout.decode().strip(),
        "packages": entries,
    }
    body = json.dumps(index, indent=2, ensure_ascii=False).encode()
    (out / "index.json").write_bytes(body)
    # Sign the file that was written: `-rawin` over stdin is not accepted by
    # every OpenSSL build, and the signature must cover the exact bytes.
    signature = subprocess.run(
        ["openssl", "pkeyutl", "-sign", "-inkey", str(args.key), "-rawin",
         "-in", str(out / "index.json")],
        capture_output=True, check=True).stdout
    (out / "index.json.sig").write_text(json.dumps({
        "key": key_id(args.key),
        "signature": base64.b64encode(signature).decode(),
    }))
    print(f"{len(entries)} package(s), signed with {key_id(args.key)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
