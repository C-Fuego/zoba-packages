# zoba-packages

The package source: the signed index and the package files it lists.

## What is here

- `source/index.json` — the index: version, generation time, and one entry per package
  (`id`, `version`, `name`, `summary`, `kind`, `origin`, `files[]` with an absolute
  `url`, `sha256` and `size`).
- `source/index.json.sig` — `{"key": "<public key id>", "signature": "<base64>"}`, an
  Ed25519 signature over the exact bytes of `index.json`.
- `source/*.zoba` — the package files the index points at.

## Development source

The index in `source/` today is signed with the **test key** that the core compiles in
(`~/.zoba` builds of zoba contain the matching public key id `82681505b459659c`), and its
`files[].url` points at `http://127.0.0.1:8099/`. It exists so the whole path — signed
index, `pkg update`, `pkg install <id>` — can be exercised end to end before a real
source is published.

To try it:

```sh
cd source && python3 -m http.server 8099
zoba config set packages.source http://127.0.0.1:8099/
zoba pkg update
zoba pkg install m2z
```

## Publishing for real

1. Generate an Ed25519 key pair; put the private key somewhere safe, never here.
2. Compile the public key into the core (`packages.source`'s trusted keys) and publish the
   key id.
3. Serve `source/` from a static host (GitHub Pages fits), with absolute `files[].url`
   values pointing at the package files.
4. Sign `index.json` after every change:

```sh
openssl pkeyutl -sign -inkey key.pem -rawin -in index.json | base64 -w0
```

and write that together with the key id into `index.json.sig`.

GNU Affero General Public License, version 3 or later. See `LICENSE`.
