# DoraHacks BUIDL Submission Copy

## Vision

Make Portaldot smart contract development easier to start, validate, and demonstrate by giving builders a small open-source kit with an ink! contract, SDK scripts, and a clear demo path.

## Project Description

Portaldot Contract Starter Kit is a lightweight MVP for the Portaldot Online Mini Hackathon S1. It provides an open-source ink! milestone escrow contract and Python helper scripts for interacting with Portaldot through Substrate-compatible APIs.

The sample contract locks native POT in an escrow at deployment time. A payer sets the payee and deposit amount, then can release the funds when a milestone is completed or refund them if the milestone is cancelled. The project is intentionally small and easy to review, but it demonstrates a real Web3 workflow for contributor payments, grants, and milestone-based delivery.

## About / Flow

The core contract is `contracts/milestone_escrow/lib.rs`. It stores the payer, payee, locked amount, and escrow status. The constructor is payable, so the deployed contract starts with a locked POT deposit. Public messages expose state reads, release, and refund. Release and refund are restricted to the payer while the escrow is active.

The Python CLI in `scripts/portaldot.py` uses `substrate-interface` and Portaldot defaults: `wss://mainnet.portaldot.io`, SS58 format `42`, and POT decimals `14`. It supports read-only chain info and balance checks, plus explicit write commands for deploy, release, and refund.

## Demo Explanation

The demo video should show the public GitHub repo, README, contract code, local Rust tests, optional `cargo contract build`, and the Python `chain-info` command. If a funded Portaldot account is available, it can also show balance checks and a dry-run release call. Write operations require an explicit seed URI and POT for gas.

## Links

GitHub repository: https://github.com/gandio12138/portaldot-contract-starter-kit

Portaldot developer docs: https://portaldot-dev.readthedocs.io/en/latest/
