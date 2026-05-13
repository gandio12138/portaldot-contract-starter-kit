#!/usr/bin/env python3
"""Portaldot helper CLI for the MilestoneEscrow starter kit.

Defaults are aligned with the Portaldot developer docs:
- WebSocket: wss://mainnet.portaldot.io
- SS58 format: 42
- Native token: POT, 14 decimals

Write commands require PORTALDOT_SEED_URI or --seed-uri.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from substrateinterface import Keypair, SubstrateInterface
from substrateinterface.contracts import ContractCode, ContractInstance
from substrateinterface.exceptions import SubstrateRequestException


DEFAULT_WS = "wss://mainnet.portaldot.io"
DEFAULT_SS58 = 42
TYPE_REGISTRY_PRESET = "substrate-node-template"
DEFAULT_WS_TIMEOUT_SECONDS = 15
POT_DECIMALS = 14
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METADATA = PROJECT_ROOT / "contracts" / "milestone_escrow" / "target" / "ink" / "milestone_escrow.json"
DEFAULT_WASM = PROJECT_ROOT / "contracts" / "milestone_escrow" / "target" / "ink" / "milestone_escrow.wasm"
LOCALHOSTS = {"127.0.0.1", "localhost", "::1"}
PROXY_ENV_KEYS = (
    "http_proxy",
    "https_proxy",
    "all_proxy",
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
)


def disable_proxy_for_localhost(url: str) -> None:
    host = urlparse(url).hostname
    if host not in LOCALHOSTS:
        return
    for key in PROXY_ENV_KEYS:
        os.environ.pop(key, None)
    os.environ["NO_PROXY"] = "127.0.0.1,localhost,::1"


def connect(url: str) -> SubstrateInterface:
    disable_proxy_for_localhost(url)
    timeout = int(os.environ.get("PORTALDOT_WS_TIMEOUT", DEFAULT_WS_TIMEOUT_SECONDS))
    return SubstrateInterface(
        url=url,
        ss58_format=DEFAULT_SS58,
        type_registry_preset=TYPE_REGISTRY_PRESET,
        ws_options={"timeout": timeout},
    )


def make_keypair(seed_uri: str | None) -> Keypair:
    seed = seed_uri or os.environ.get("PORTALDOT_SEED_URI")
    if not seed:
        raise SystemExit("Missing seed. Set PORTALDOT_SEED_URI or pass --seed-uri.")
    return Keypair.create_from_uri(seed, ss58_format=DEFAULT_SS58)


def format_pot(planck: int) -> str:
    value = planck / 10**POT_DECIMALS
    return f"{value:.8f} POT"


def display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def existential_deposit(substrate: SubstrateInterface) -> int:
    return int(substrate.get_constant("Balances", "ExistentialDeposit").value)


def contracts_pallet_version(substrate: SubstrateInterface) -> int | None:
    try:
        return int(substrate.query("Contracts", "PalletVersion").value)
    except Exception:
        return None


def account_balance(substrate: SubstrateInterface, address: str) -> tuple[int, int]:
    result = substrate.query("System", "Account", [address])
    return int(result.value["data"]["free"]), int(result.value["data"]["reserved"])


def chain_info(args: argparse.Namespace) -> None:
    substrate = connect(args.url)
    print("chain:", substrate.chain)
    print("node:", substrate.name, substrate.version)
    print("websocket:", args.url)
    print("ss58_format:", DEFAULT_SS58)
    print("type_registry_preset:", TYPE_REGISTRY_PRESET)
    print("token:", "POT")
    print("decimals:", POT_DECIMALS)
    ed = existential_deposit(substrate)
    print("existential_deposit:", format_pot(ed), f"({ed})")
    version = contracts_pallet_version(substrate)
    print(
        "contracts_pallet_version:",
        version if version is not None else "<unavailable>",
    )
    call_function = substrate.get_metadata_call_function("Contracts", "instantiate_with_code")
    if call_function:
        args = ", ".join(f"{arg.name}:{arg.type}" for arg in call_function.args)
        print("contracts_instantiate_with_code_args:", args)
    else:
        print("contracts_instantiate_with_code_args: <unavailable>")


def balance(args: argparse.Namespace) -> None:
    substrate = connect(args.url)
    address = args.address
    if not address:
        address = make_keypair(args.seed_uri).ss58_address

    free, reserved = account_balance(substrate, address)
    print("address:", address)
    print("free:", format_pot(free), f"({free})")
    print("reserved:", format_pot(reserved), f"({reserved})")


def preflight(args: argparse.Namespace) -> None:
    substrate = connect(args.url)
    keypair = make_keypair(args.seed_uri)
    free, reserved = account_balance(substrate, keypair.ss58_address)
    ed = existential_deposit(substrate)
    metadata = Path(args.metadata)
    wasm = Path(args.wasm)

    print("chain:", substrate.chain)
    print("address:", keypair.ss58_address)
    print("free:", format_pot(free), f"({free})")
    print("reserved:", format_pot(reserved), f"({reserved})")
    print("existential_deposit:", format_pot(ed), f"({ed})")
    print("planned_escrow_deposit:", format_pot(args.deposit), f"({args.deposit})")
    print("metadata_exists:", metadata.exists(), display_path(metadata))
    print("wasm_exists:", wasm.exists(), display_path(wasm))

    minimum_before_fees = ed + args.deposit
    if free <= ed:
        print("status: insufficient balance for existential deposit")
    elif free <= minimum_before_fees:
        print("status: insufficient balance for ED plus planned escrow deposit")
    elif not metadata.exists() or not wasm.exists():
        print("status: missing contract artifacts; run `make bundle`")
    else:
        print("status: preflight passed; keep extra POT available for gas and storage deposit")


def call_arg_names(call_function: Any) -> set[str]:
    return {arg.name for arg in call_function.args}


def call_arg_type(call_function: Any, name: str) -> str:
    for arg in call_function.args:
        if arg.name == name:
            return str(arg.type)
    return ""


def deployment_gas_limit(call_function: Any, args: argparse.Namespace) -> int | dict[str, int]:
    gas_type = call_arg_type(call_function, "gas_limit")
    arg_names = call_arg_names(call_function)
    if (
        "storage_deposit_limit" in arg_names
        or "WeightV2" in gas_type
        or "proof_size" in gas_type
    ):
        return {"ref_time": args.ref_time, "proof_size": args.proof_size}
    return args.gas_limit


def deployed_contract_address(receipt: Any, substrate: SubstrateInterface) -> str | None:
    for event in receipt.triggered_events:
        if substrate.implements_scaleinfo():
            value = event.value.get("event", {})
            if value.get("event_id") == "Instantiated":
                return value.get("attributes", {}).get("contract")
        elif getattr(event, "event", None) and event.event.name == "Instantiated":
            return event.params[1]["value"]
    return None


def event_summary(event: Any) -> str:
    value = getattr(event, "value", None)
    if isinstance(value, dict):
        event_data = value.get("event", {})
        module = event_data.get("module_id", value.get("module_id", "<unknown>"))
        event_id = event_data.get("event_id", value.get("event_id", "<unknown>"))
        attributes = event_data.get("attributes", value.get("attributes", []))
        return f"{module}.{event_id} {attributes}"
    if getattr(event, "event", None):
        module = getattr(event.event, "module", "<unknown>")
        name = getattr(event.event, "name", "<unknown>")
        params = getattr(event, "params", [])
        return f"{module}.{name} {params}"
    return str(event)


def print_triggered_events(receipt: Any) -> None:
    events = getattr(receipt, "triggered_events", [])
    if not events:
        print("events: <none>")
        return
    print("events:")
    for event in events:
        print("-", event_summary(event))


def deploy(args: argparse.Namespace) -> None:
    substrate = connect(args.url)
    keypair = make_keypair(args.seed_uri)
    metadata = Path(args.metadata)
    wasm = Path(args.wasm)
    if not metadata.exists() or not wasm.exists():
        raise SystemExit(
            "Missing contract artifacts. Run `make bundle` from the repo root first."
        )

    code = ContractCode.create_from_contract_files(
        metadata_file=str(metadata),
        wasm_file=str(wasm),
        substrate=substrate,
    )
    print("deploying from:", keypair.ss58_address)
    print("payee:", args.payee)
    print("deposit:", args.deposit, "raw POT base units")

    call_function = substrate.get_metadata_call_function("Contracts", "instantiate_with_code")
    if not call_function:
        raise SystemExit("Contracts.instantiate_with_code is not available on this node.")

    arg_names = call_arg_names(call_function)
    value_key = "value" if "value" in arg_names else "endowment"
    call_params: dict[str, Any] = {
        value_key: args.deposit,
        "gas_limit": deployment_gas_limit(call_function, args),
        "code": f"0x{code.wasm_bytes.hex()}",
        "data": code.metadata.generate_constructor_data("new", {"payee": args.payee}).to_hex(),
        "salt": args.salt,
    }
    if "storage_deposit_limit" in arg_names:
        call_params["storage_deposit_limit"] = args.storage_deposit_limit

    call = substrate.compose_call(
        call_module="Contracts",
        call_function="instantiate_with_code",
        call_params=call_params,
    )
    extrinsic = substrate.create_signed_extrinsic(call=call, keypair=keypair)
    receipt = substrate.submit_extrinsic(extrinsic, wait_for_inclusion=True)

    print("extrinsic_hash:", receipt.extrinsic_hash)
    print("block_hash:", receipt.block_hash)
    print("success:", receipt.is_success)
    if not receipt.is_success:
        print("error:", receipt.error_message)
        print_triggered_events(receipt)
        raise SystemExit(1)

    contract_address = deployed_contract_address(receipt, substrate)
    if contract_address:
        print("contract:", contract_address)
    else:
        print("contract: <not found in events>")
    if not args.no_events:
        print_triggered_events(receipt)


def contract_instance(args: argparse.Namespace) -> tuple[ContractInstance, Keypair]:
    substrate = connect(args.url)
    keypair = make_keypair(args.seed_uri)
    contract = ContractInstance.create_from_address(
        contract_address=args.contract,
        metadata_file=str(Path(args.metadata)),
        substrate=substrate,
    )
    return contract, keypair


def read_escrow(args: argparse.Namespace) -> None:
    contract, keypair = contract_instance(args)
    result = contract.read(keypair, "get_escrow")
    print(result.contract_result_data)


def dry_run_summary(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            "result": value.get("result"),
            "storage_deposit": value.get("storage_deposit"),
        }
    return value


def exec_message(args: argparse.Namespace, message: str) -> None:
    contract, keypair = contract_instance(args)
    dry_run = contract.read(keypair, message)
    print("dry_run:", dry_run_summary(dry_run.value))
    print("gas_required:", dry_run.gas_required)

    if args.dry_run:
        return

    try:
        receipt = contract.exec(keypair, message, args={}, gas_limit=dry_run.gas_required)
    except SubstrateRequestException as exc:
        raise SystemExit(f"failed to submit {message}: {exc}") from exc

    print("success:", receipt.is_success)
    if receipt.is_success:
        print("events:", receipt.contract_events)
    else:
        print("error:", receipt.error_message)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Portaldot MilestoneEscrow helper")
    parser.add_argument("--url", default=os.environ.get("PORTALDOT_WS", DEFAULT_WS))
    parser.add_argument("--seed-uri", default=None)

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("chain-info").set_defaults(func=chain_info)

    balance_parser = sub.add_parser("balance")
    balance_parser.add_argument("--address")
    balance_parser.set_defaults(func=balance)

    preflight_parser = sub.add_parser("preflight")
    preflight_parser.add_argument("--deposit", type=int, default=0, help="Planned escrow deposit in raw POT base units")
    preflight_parser.add_argument("--metadata", default=str(DEFAULT_METADATA))
    preflight_parser.add_argument("--wasm", default=str(DEFAULT_WASM))
    preflight_parser.set_defaults(func=preflight)

    deploy_parser = sub.add_parser("deploy")
    deploy_parser.add_argument("--payee", required=True)
    deploy_parser.add_argument("--deposit", type=int, required=True, help="Raw POT base units")
    deploy_parser.add_argument("--metadata", default=str(DEFAULT_METADATA))
    deploy_parser.add_argument("--wasm", default=str(DEFAULT_WASM))
    deploy_parser.add_argument("--gas-limit", type=int, default=1_000_000_000_000)
    deploy_parser.add_argument("--ref-time", type=int, default=25_990_000_000)
    deploy_parser.add_argument("--proof-size", type=int, default=11_990_383_647_911_208_550)
    deploy_parser.add_argument("--storage-deposit-limit", type=int, default=None)
    deploy_parser.add_argument("--salt", default="")
    deploy_parser.add_argument("--no-events", action="store_true", help="Hide triggered events after a successful deploy")
    deploy_parser.set_defaults(func=deploy)

    for name, func in (("read", read_escrow), ("release", None), ("refund", None)):
        message_parser = sub.add_parser(name)
        message_parser.add_argument("--contract", required=True)
        message_parser.add_argument("--metadata", default=str(DEFAULT_METADATA))
        if name in {"release", "refund"}:
            message_parser.add_argument("--dry-run", action="store_true")
            message_parser.set_defaults(func=lambda a, msg=name: exec_message(a, msg))
        else:
            message_parser.set_defaults(func=func)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    func: Any = args.func
    func(args)


if __name__ == "__main__":
    main()
