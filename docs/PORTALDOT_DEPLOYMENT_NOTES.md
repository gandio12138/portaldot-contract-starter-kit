# Portaldot Deployment Notes

This note records the native deployment path used for the Portaldot Online Mini
Hackathon S1 submission.

## Official Season 1 Setup

Portaldot hackathon support confirmed that Season 1 runs on localhost as the
official setup:

- A local Portaldot dev node runs the real Portaldot runtime.
- The local node uses POT for on-chain fees.
- A local transaction hash counts as native deployment evidence.
- No public deployment endpoint exists yet.
- Localhost is therefore the intended Season 1 deployment environment, not a
  workaround.

## Current Submission Path

The project uses a reproducible local contracts node for development,
deployment, and demo recording:

- Endpoint: `ws://127.0.0.1:9944`
- Node: `substrate-contracts-node 0.42.0`
- Contracts pallet version observed locally: `16`
- Contract stack: ink! `5.1.1` plus cargo-contract `5.x`
- Local payer: `//Alice`
- Default local payee in the Makefile: `//Bob`
- Default escrow deposit: `100000000000000` base units, equal to `1 POT`
- Evidence source: `make demo-local-with-node`, saved to
  `.demo/latest-evidence.txt`

The local node runs with `--tmp`, so contract address, transaction hash, and
block hash are per-run evidence. For the final video/submission, use the values
printed in the recording and saved in `.demo/latest-evidence.txt`.

## Latest Local Native Deployment Evidence

```text
Local demo run: 20260513-160925
Endpoint: ws://127.0.0.1:9944
Node: Substrate Contracts Node 0.42.0-f209befc88c
Contracts pallet version: 16
Contract address: 5Cmpc4fNTRBTjUxihioNL4w5ZJMGsQ9wLVvEuGhFa5ifG52g
Transaction hash: 0x618123bfed63cbd14fe5c13b2dcb789a149d3d4268be8304e78c2074148db01a
Block hash: 0x71c340bbce34a96310b77b106a22512beffd1325a31258c81fae176235b54d86
```

## Local Commands

After installing the local contracts node binary described in `README.md`, the
recommended recording command is:

```bash
make demo-local-with-node DEMO_COLOR=always
```

It starts the local node in the background if needed, runs validation,
deployment, state read, and release dry-run, then prints a final evidence
summary.

Manual equivalent:

```bash
make local-node
make test
make build
make bundle
source .venv/bin/activate
make local-chain-info
make local-balance
make local-preflight
make local-deploy
```

Capture the `extrinsic_hash`, `block_hash`, and `contract` address printed by
`make local-deploy`, then verify state:

```bash
make local-read LOCAL_CONTRACT=<contract-address>
make local-release-dry-run LOCAL_CONTRACT=<contract-address>
```

If the shell has a local proxy configured, the Makefile and Python script clear
proxy variables for localhost calls so `ws://127.0.0.1:9944` connects directly.
