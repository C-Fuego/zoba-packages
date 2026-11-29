# zoba-packages

The package source: the signed index and the package files it lists.

## What is here

- `source/index.json` — the index: version, generation time, and one entry per package
  (`id`, `version`, `name`, `summary`, `kind`, `origin`, `files[]` with an absolute
  `url`, `sha256` and `size`).
- `source/index.json.sig` — `{"key": "<public key id>", "signature": "<base64>"}`, an
  Ed25519 signature over the exact bytes of `index.json`.
- `source/*.zoba` — the package files the index points at.

## The source

The index in `source/` is signed with the key whose public half the core trusts
(id `91595da2ad854ed9`), and `files[].url` points at
`https://c-fuego.github.io/zoba-packages/source/`. The repository is public and
GitHub Pages serves it from `main`, so this is the address to give a core:

```sh
zoba config set packages.source https://c-fuego.github.io/zoba-packages/source/
zoba pkg update
zoba pkg install m2z
```

## Adding or updating a package

```sh
zoba pkg pack <package folder> -o source            # writes <id>-<version>.zoba
tools/make-index.py --packages source \
  --base https://c-fuego.github.io/zoba-packages/source \
  --key ~/.zoba-source/key.pem                    # the private key, never in this repo
git add -A && git commit -m "feat(源): …" && git push
```

`make-index.py` reads each package's manifest out of its `.zoba`, hashes the file,
and writes `index.json` plus `index.json.sig` (`{"key", "signature"}`). Every
change needs a fresh signature; `pkg update` refuses an index whose signature does
not match.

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
