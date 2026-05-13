#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PYTHON="${PYTHON:-.venv/bin/python}"
LOCAL_NODE_BIN="${LOCAL_NODE_BIN:-/tmp/portaldot-local-node/substrate-contracts-node-mac/substrate-contracts-node}"
LOCAL_WS="${LOCAL_WS:-ws://127.0.0.1:9944}"
LOCAL_SEED_URI="${LOCAL_SEED_URI:-//Alice}"
LOCAL_PAYEE="${LOCAL_PAYEE:-5FHneW46xGXgs5mUiveU4sbTyGBzmstUspZC92UhjJM694ty}"
LOCAL_DEPOSIT="${LOCAL_DEPOSIT:-100000000000000}"
LOCAL_REF_TIME="${LOCAL_REF_TIME:-590891658}"
LOCAL_PROOF_SIZE="${LOCAL_PROOF_SIZE:-35058}"
LOCAL_SALT="${LOCAL_SALT:-demo-$(date +%s)}"

START_NODE=0
KEEP_NODE=0
SKIP_BUILD=0

RUN_ID="$(date +%Y%m%d-%H%M%S)"
LOG_DIR="$ROOT_DIR/.demo"
CHAIN_LOG="$LOG_DIR/chain-info-$RUN_ID.log"
TEST_LOG="$LOG_DIR/test-$RUN_ID.log"
BUILD_LOG="$LOG_DIR/build-$RUN_ID.log"
BUNDLE_LOG="$LOG_DIR/bundle-$RUN_ID.log"
DEPLOY_LOG="$LOG_DIR/deploy-$RUN_ID.log"
READ_LOG="$LOG_DIR/read-$RUN_ID.log"
DRY_RUN_LOG="$LOG_DIR/release-dry-run-$RUN_ID.log"
EVIDENCE_FILE="$LOG_DIR/evidence-$RUN_ID.txt"
LATEST_EVIDENCE="$LOG_DIR/latest-evidence.txt"
NODE_LOG="$LOG_DIR/local-node-$RUN_ID.log"
NODE_PID=""

NO_PROXY_ENV=(
  env
  -u http_proxy
  -u https_proxy
  -u all_proxy
  -u HTTP_PROXY
  -u HTTPS_PROXY
  -u ALL_PROXY
  NO_PROXY=127.0.0.1,localhost,::1
)

usage() {
  cat <<'EOF'
Usage:
  scripts/local_demo.sh [--start-node] [--skip-build] [--keep-node]

Options:
  --start-node  Start the local contracts node in the background if it is not running.
  --skip-build  Skip make test/build/bundle and use existing artifacts.
  --keep-node   Keep the background node running after the demo.

Environment overrides:
  LOCAL_PAYEE=<ss58> LOCAL_DEPOSIT=<raw base units> scripts/local_demo.sh
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --start-node)
      START_NODE=1
      ;;
    --skip-build)
      SKIP_BUILD=1
      ;;
    --keep-node)
      KEEP_NODE=1
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
  shift
done

export CARGO_TERM_COLOR="${CARGO_TERM_COLOR:-never}"

DEMO_COLOR="${DEMO_COLOR:-auto}"
if [[ "$DEMO_COLOR" == "always" || ( "$DEMO_COLOR" == "auto" && -t 1 && -z "${NO_COLOR:-}" ) ]]; then
  RESET=$'\033[0m'
  BOLD=$'\033[1m'
  DIM=$'\033[2m'
  RED=$'\033[31m'
  GREEN=$'\033[32m'
  YELLOW=$'\033[33m'
  CYAN=$'\033[36m'
  BLUE=$'\033[34m'
else
  RESET=""
  BOLD=""
  DIM=""
  RED=""
  GREEN=""
  YELLOW=""
  CYAN=""
  BLUE=""
fi

paint() {
  local color="$1"
  shift
  printf '%s%s%s' "$color" "$*" "$RESET"
}

banner() {
  printf '\n'
  paint "$CYAN$BOLD" '+------------------------------------------------------------------+'
  printf '\n'
  paint "$CYAN$BOLD" '| PORTALDOT LOCAL CONTRACT DEMO                                    |'
  printf '\n'
  paint "$CYAN$BOLD" '| Milestone Escrow | ink! 5 | Local reproducible deployment        |'
  printf '\n'
  paint "$CYAN$BOLD" '+------------------------------------------------------------------+'
  printf '\n'
}

section() {
  local number="$1"
  local title="$2"
  printf '\n'
  paint "$BLUE$BOLD" ">> [$number] $title"
  printf '\n'
  paint "$BLUE" '--------------------------------------------------------------------'
  printf '\n'
}

kv() {
  local key="$1"
  local value="$2"
  printf '%s%-24s%s %s\n' "$DIM" "$key" "$RESET" "$value"
}

ok_line() {
  local message="$1"
  printf '%s[OK]%s %s\n' "$GREEN$BOLD" "$RESET" "$message"
}

warn_line() {
  local message="$1"
  printf '%s[SKIP]%s %s\n' "$YELLOW$BOLD" "$RESET" "$message"
}

cmd_line() {
  printf '%s$%s %s\n' "$DIM" "$RESET" "$*"
}

artifact_line() {
  printf '  %s->%s %s\n' "$CYAN" "$RESET" "$1"
}

fail() {
  printf '%s[ERROR]%s %s\n' "$RED$BOLD" "$RESET" "$*" >&2
  exit 1
}

rel_path() {
  local path="$1"
  case "$path" in
    "$ROOT_DIR")
      printf '.\n'
      ;;
    "$ROOT_DIR"/*)
      printf '.%s\n' "${path#$ROOT_DIR}"
      ;;
    *)
      printf '%s\n' "$path"
      ;;
  esac
}

run_logged() {
  local label="$1"
  local output_file="$2"
  shift 2

  cmd_line "$*"
  set +e
  "$@" >"$output_file" 2>&1
  local status="$?"
  set -e

  if [[ "$status" -ne 0 ]]; then
    printf '%s[FAIL]%s %s\n' "$RED$BOLD" "$RESET" "$label"
    kv "Log" "$(rel_path "$output_file")"
    tail -n 80 "$output_file" >&2 || true
    return "$status"
  fi

  ok_line "$label"
  kv "Log" "$(rel_path "$output_file")"
}

run_capture() {
  local output_file="$1"
  shift
  set +e
  "$@" 2>&1 | tee "$output_file"
  local status="${PIPESTATUS[0]}"
  set -e
  return "$status"
}

portaldot() {
  "${NO_PROXY_ENV[@]}" \
    PORTALDOT_WS="$LOCAL_WS" \
    PORTALDOT_SEED_URI="$LOCAL_SEED_URI" \
    "$PYTHON" scripts/portaldot.py "$@"
}

node_online() {
  portaldot chain-info >/dev/null 2>&1
}

cleanup() {
  if [[ -n "$NODE_PID" && "$KEEP_NODE" -eq 0 ]]; then
    if kill -0 "$NODE_PID" >/dev/null 2>&1; then
      kill "$NODE_PID" >/dev/null 2>&1 || true
      wait "$NODE_PID" >/dev/null 2>&1 || true
    fi
  fi
}
trap cleanup EXIT

wait_for_node() {
  for _ in {1..30}; do
    if node_online; then
      return 0
    fi
    sleep 1
  done
  return 1
}

start_node_if_needed() {
  if node_online; then
    ok_line "local node already online"
    kv "Endpoint" "$LOCAL_WS"
    return
  fi

  [[ -x "$LOCAL_NODE_BIN" ]] || fail "Local node binary not found: $LOCAL_NODE_BIN"

  mkdir -p "$LOG_DIR"
  "$LOCAL_NODE_BIN" \
    --dev \
    --tmp \
    --rpc-port 9944 \
    --rpc-methods unsafe \
    --finalize-delay-sec 1 \
    >"$NODE_LOG" 2>&1 &
  NODE_PID="$!"

  ok_line "local contracts node started"
  kv "PID" "$NODE_PID"
  kv "Node log" "$(rel_path "$NODE_LOG")"

  if ! wait_for_node; then
    tail -n 40 "$NODE_LOG" >&2 || true
    fail "Local node did not become ready at $LOCAL_WS"
  fi
}

require_node() {
  if ! node_online; then
    fail "Local node is not reachable at $LOCAL_WS. Run 'make local-node' in another terminal, or run 'make demo-local-with-node'."
  fi
}

command -v make >/dev/null 2>&1 || fail "make is required"
[[ -x "$PYTHON" ]] || fail "Python venv not found at $PYTHON. Run: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
mkdir -p "$LOG_DIR"

banner
kv "Repo" "$(basename "$ROOT_DIR")"
kv "Endpoint" "$LOCAL_WS"
kv "Payer seed" "$LOCAL_SEED_URI"
kv "Payee" "$LOCAL_PAYEE"
kv "Escrow deposit" "$LOCAL_DEPOSIT raw base units"

if [[ "$START_NODE" -eq 1 ]]; then
  section "00" "Start Local Node"
  start_node_if_needed
else
  require_node
fi

if [[ "$SKIP_BUILD" -eq 0 ]]; then
  section "01" "Test And Build"
  run_logged "unit tests passed" "$TEST_LOG" make test
  run_logged "contract Wasm build passed" "$BUILD_LOG" make build
  run_logged "contract bundle generated" "$BUNDLE_LOG" make bundle
  kv "Artifacts" "ready"
  artifact_line "contracts/milestone_escrow/target/ink/milestone_escrow.wasm"
  artifact_line "contracts/milestone_escrow/target/ink/milestone_escrow.json"
  artifact_line "contracts/milestone_escrow/target/ink/milestone_escrow.contract"
else
  section "01" "Test And Build"
  warn_line "using existing target/ink artifacts"
fi

section "02" "Chain Info"
run_capture "$CHAIN_LOG" portaldot chain-info

section "03" "Signer Balance"
portaldot balance

section "04" "Deployment Preflight"
portaldot preflight --deposit "$LOCAL_DEPOSIT"

section "05" "Deploy MilestoneEscrow"
run_capture "$DEPLOY_LOG" \
  portaldot deploy \
    --payee "$LOCAL_PAYEE" \
    --deposit "$LOCAL_DEPOSIT" \
    --ref-time "$LOCAL_REF_TIME" \
    --proof-size "$LOCAL_PROOF_SIZE" \
    --salt "$LOCAL_SALT" \
    --no-events

CONTRACT_ADDRESS="$(awk '/^contract:/ {print $2}' "$DEPLOY_LOG" | tail -n 1)"
EXTRINSIC_HASH="$(awk '/^extrinsic_hash:/ {print $2}' "$DEPLOY_LOG" | tail -n 1)"
BLOCK_HASH="$(awk '/^block_hash:/ {print $2}' "$DEPLOY_LOG" | tail -n 1)"
NODE_VERSION="$(awk -F': ' '/^node:/ {print $2}' "$CHAIN_LOG" | tail -n 1)"
PALLET_VERSION="$(awk -F': ' '/^contracts_pallet_version:/ {print $2}' "$CHAIN_LOG" | tail -n 1)"

[[ -n "$CONTRACT_ADDRESS" ]] || fail "Could not find deployed contract address in $(rel_path "$DEPLOY_LOG")"

section "06" "Read Escrow State"
run_capture "$READ_LOG" portaldot read --contract "$CONTRACT_ADDRESS"

section "07" "Release Dry Run"
run_capture "$DRY_RUN_LOG" portaldot release --contract "$CONTRACT_ADDRESS" --dry-run

section "08" "Demo Evidence Summary"
{
  printf 'Local demo run: %s\n' "$RUN_ID"
  printf 'Endpoint: %s\n' "$LOCAL_WS"
  printf 'Node: %s\n' "$NODE_VERSION"
  printf 'Contracts pallet version: %s\n' "$PALLET_VERSION"
  printf 'Payer seed: %s\n' "$LOCAL_SEED_URI"
  printf 'Payee: %s\n' "$LOCAL_PAYEE"
  printf 'Escrow deposit: %s raw base units\n' "$LOCAL_DEPOSIT"
  printf 'Contract address: %s\n' "$CONTRACT_ADDRESS"
  printf 'Extrinsic hash: %s\n' "$EXTRINSIC_HASH"
  printf 'Block hash: %s\n' "$BLOCK_HASH"
  printf 'Read state log: %s\n' "$(rel_path "$READ_LOG")"
  printf 'Release dry-run log: %s\n' "$(rel_path "$DRY_RUN_LOG")"
} >"$EVIDENCE_FILE"

cp "$EVIDENCE_FILE" "$LATEST_EVIDENCE"

paint "$CYAN$BOLD" '+------------------------------------------------------------------+'
printf '\n'
kv "Local demo run" "$RUN_ID"
kv "Endpoint" "$LOCAL_WS"
kv "Node" "$NODE_VERSION"
kv "Contracts pallet" "$PALLET_VERSION"
kv "Payer seed" "$LOCAL_SEED_URI"
kv "Payee" "$LOCAL_PAYEE"
kv "Escrow deposit" "$LOCAL_DEPOSIT raw base units"
kv "Contract address" "$CONTRACT_ADDRESS"
kv "Extrinsic hash" "$EXTRINSIC_HASH"
kv "Block hash" "$BLOCK_HASH"
kv "Read state log" "$(rel_path "$READ_LOG")"
kv "Release dry-run log" "$(rel_path "$DRY_RUN_LOG")"
paint "$CYAN$BOLD" '+------------------------------------------------------------------+'
printf '\n'

ok_line "evidence saved"
kv "Evidence file" "$(rel_path "$EVIDENCE_FILE")"
kv "Latest alias" "$(rel_path "$LATEST_EVIDENCE")"
