# abi-selector-extract

Reads an ABI JSON document and prints the 4-byte selector of every function
and the 32-byte topic hash of every event. Signatures are canonicalised before
hashing, so tuple arguments are expanded to their component types.

## Quick start

git clone https://github.com/hatspoppin718/abi-selector-extract
cd abi-selector-extract
python -m abiextract token.abi.json --selectors --events

Both a bare entry array and an artifact object with an `abi` key are accepted.

## Flags

| Flag | Argument | Default | Purpose |
| --- | --- | --- | --- |
| `abi` | path | required | ABI document to read |
| `--selectors` | none | off | print function selectors |
| `--events` | none | off | print event topic hashes |
| `--json` | none | off | emit the report as JSON |
| `--indent` | integer | `2` | indentation used with `--json` |

At least one of `--selectors` or `--events` is required. `--json` changes the
output shape only; the computed hashes are identical in both modes.

## Sample

`token.abi.json`:

```json
{
  "abi": [
    {
      "type": "function",
      "name": "transfer",
      "inputs": [
        {"name": "to", "type": "address"},
        {"name": "amount", "type": "uint256"}
      ]
    }
  ]
}
```

Output:

```
$ python -m abiextract token.abi.json --selectors
a9059cbb  transfer(address,uint256)
```

With `--selectors --json` the same document produces:

```json
{
  "functions": [
    {
      "signature": "transfer(address,uint256)",
      "selector": "a9059cbb"
    }
  ]
}
```

## Exit codes

`0` on success, `2` for an unreadable file, malformed JSON, or an unrecognised
document shape. Usage errors raised by argparse also exit `2`.

## Tests

python -m unittest discover -s tests

Selector and topic vectors come from well-known ERC-20 signatures, so a
failing hash points at the Keccak implementation rather than the parser.
