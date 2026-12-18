#!/usr/bin/env bash
set -Eeuo pipefail
IFS=$'\n\t'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_REPO="$(cd "${SCRIPT_DIR}/.." && pwd)"
HELPER="${SCRIPT_DIR}/init_helper.py"

TMP_WORK_DIR=""
cleanup() {
  local exit_code=$?
  if [[ -n "${TMP_WORK_DIR:-}" && -d "${TMP_WORK_DIR}" ]]; then
    rm -rf "${TMP_WORK_DIR}"
  fi
  exit "${exit_code}"
}
trap cleanup EXIT INT TERM

usage() {
  cat <<'EOF'
Usage: ./scripts/init-project.sh TARGET_DIR [OPTIONS]

Options:
  --test-cmd "CMD"           Project test command (e.g. "pytest -q", "npm test")
  --test-dir "DIR"           Test directory (default: "tests")
  --extra-secrets "P1,P2"    Comma-separated extra sensitive file patterns
  --skill-mode MODE          copy | symlink | skip (default: copy)
  --local-only               Register ignore patterns in .git/info/exclude instead of .gitignore
  --init-git                 Initialize git repository if TARGET_DIR is not a git repo
  --skip-speckit             Skip running 'specify init --here --integration agy'
  --dry-run                  Preview planned actions without modifying any files
  --non-interactive          Fail immediately (exit 1) if required inputs are missing
  --live-smoke               Run opt-in live 'nim_worker.py status' smoke check
  --help                     Show this help and exit codes

Exit Codes:
  0  Success (including lossless preservation with .nim-worker-init/*.proposed merge guides)
  1  Invalid arguments, forbidden TARGET_DIR, missing non-interactive input, or --live-smoke failure
  2  Missing mandatory system dependency (git/python3) or missing agy-nim-worker source files
EOF
}

TARGET_RAW=""
TEST_CMD=""
TEST_DIR="tests"
EXTRA_SECRETS=""
SKILL_MODE="copy"
LOCAL_ONLY=false
INIT_GIT=false
SKIP_SPECKIT=false
DRY_RUN=false
NON_INTERACTIVE=false
LIVE_SMOKE=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --help|-h)
      usage
      exit 0
      ;;
    --test-cmd)
      [[ $# -ge 2 ]] || { echo "Error: --test-cmd requires a value" >&2; exit 1; }
      TEST_CMD="$2"; shift 2 ;;
    --test-dir)
      [[ $# -ge 2 ]] || { echo "Error: --test-dir requires a value" >&2; exit 1; }
      TEST_DIR="$2"; shift 2 ;;
    --extra-secrets)
      [[ $# -ge 2 ]] || { echo "Error: --extra-secrets requires a value" >&2; exit 1; }
      EXTRA_SECRETS="$2"; shift 2 ;;
    --skill-mode)
      [[ $# -ge 2 ]] || { echo "Error: --skill-mode requires a value" >&2; exit 1; }
      SKILL_MODE="$2"; shift 2 ;;
    --local-only)
      LOCAL_ONLY=true; shift ;;
    --init-git)
      INIT_GIT=true; shift ;;
    --skip-speckit)
      SKIP_SPECKIT=true; shift ;;
    --dry-run)
      DRY_RUN=true; shift ;;
    --non-interactive)
      NON_INTERACTIVE=true; shift ;;
    --live-smoke)
      LIVE_SMOKE=true; shift ;;
    -*)
      echo "Error: Unknown option: $1" >&2
      exit 1 ;;
    *)
      if [[ -z "$TARGET_RAW" ]]; then
        TARGET_RAW="$1"; shift
      else
        echo "Error: Unexpected positional argument: $1" >&2
        exit 1
      fi ;;
  esac
done

if [[ -z "$TARGET_RAW" ]]; then
  echo "Error: TARGET_DIR is required" >&2
  usage >&2
  exit 1
fi

case "$SKILL_MODE" in
  copy|symlink|skip) ;;
  *) echo "Error: --skill-mode must be copy, symlink, or skip" >&2; exit 1 ;;
esac

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 is required" >&2
  exit 2
fi
if ! command -v git >/dev/null 2>&1; then
  echo "Error: git is required" >&2
  exit 2
fi

PY_BIN="${SOURCE_REPO}/.venv/bin/python"
if [[ ! -x "$PY_BIN" ]]; then
  PY_BIN="$(command -v python3)"
fi

for req in \
  "${HELPER}" \
  "${SOURCE_REPO}/templates/GEMINI.md.template" \
  "${SOURCE_REPO}/templates/constitution-tdd.md.template" \
  "${SOURCE_REPO}/templates/pre-commit.template" \
  "${SOURCE_REPO}/.agents/skills/nim-worker/SKILL.md" \
  "${SOURCE_REPO}/.agents/skills/nim-worker/scripts/nim_worker.py"; do
  if [[ ! -f "$req" ]]; then
    echo "Error: Missing source file in agy-nim-worker: $req" >&2
    exit 2
  fi
done

TMP_WORK_DIR="$(mktemp -d)"

TARGET_DIR=""
if ! TARGET_DIR="$("$PY_BIN" "$HELPER" validate-target --target "$TARGET_RAW" --source-repo "$SOURCE_REPO")"; then
  exit 1
fi

if [[ -z "$TEST_CMD" ]]; then
  if [[ "$NON_INTERACTIVE" == true || ! -t 0 ]]; then
    echo "Error: --test-cmd is required in non-interactive mode" >&2
    exit 1
  fi
  read -r -p "Enter test command [pytest -q]: " TEST_CMD
  TEST_CMD="${TEST_CMD:-pytest -q}"
fi

CREATED_LIST=()
MERGE_LIST=()
APPLIED_LIST=()
SKIPPED_LIST=()
WARN_LIST=()

if [[ ! -d "$TARGET_DIR" ]]; then
  if [[ "$DRY_RUN" == true ]]; then
    echo "[dry-run] Would create directory: $TARGET_DIR"
  else
    mkdir -p "$TARGET_DIR"
  fi
fi

# Whitelist compatibility check (warning only)
WL_JSON=""
WL_JSON="$("$PY_BIN" "$HELPER" check-whitelist --test-cmd "$TEST_CMD" --repo-root "${TARGET_DIR}")"
WL_OK=""
WL_OK="$("$PY_BIN" -c 'import json,sys; d=json.loads(sys.argv[1]); print("true" if d["ok"] else "false")' "$WL_JSON")"
if [[ "$WL_OK" != "true" ]]; then
  WL_WARN=""
  WL_WARN="$("$PY_BIN" -c 'import json,sys; print(json.loads(sys.argv[1])["warning"])' "$WL_JSON")"
  WARN_LIST+=("$WL_WARN")
  echo "[warn] $WL_WARN"
fi

# Git initialization (non-destructive)
IS_GIT=false
if [[ -d "${TARGET_DIR}/.git" ]] || git -C "$TARGET_DIR" rev-parse --git-dir >/dev/null 2>&1; then
  IS_GIT=true
else
  if [[ "$INIT_GIT" == true ]]; then
    if [[ "$DRY_RUN" == true ]]; then
      echo "[dry-run] Would run: git -C \"$TARGET_DIR\" init"
      IS_GIT=true
    else
      git -C "$TARGET_DIR" init >/dev/null
      IS_GIT=true
      CREATED_LIST+=(".git/")
    fi
  elif [[ "$NON_INTERACTIVE" == false && -t 0 ]]; then
    local_ans=""
    read -r -p "Not a git repo. Run 'git init'? [y/N]: " local_ans
    if [[ "$local_ans" =~ ^[Yy]$ ]]; then
      if [[ "$DRY_RUN" == false ]]; then
        git -C "$TARGET_DIR" init >/dev/null
        IS_GIT=true
        CREATED_LIST+=(".git/")
      fi
    else
      SKIPPED_LIST+=("git init (not a git repository)")
    fi
  else
    SKIPPED_LIST+=("git hooks & exclude (not a git repository)")
  fi
fi

# Spec Kit initialization (non-destructive)
if [[ "$SKIP_SPECKIT" == true ]]; then
  SKIPPED_LIST+=("specify init (--skip-speckit)")
elif [[ -d "${TARGET_DIR}/.specify" ]]; then
  APPLIED_LIST+=(".specify/ (preserved)")
elif command -v specify >/dev/null 2>&1; then
  if [[ "$DRY_RUN" == true ]]; then
    echo "[dry-run] Would run: specify init --here --integration agy --force --script py --ignore-agent-tools in $TARGET_DIR"
  else
    (cd "$TARGET_DIR" && specify init --here --integration agy --force --script py --ignore-agent-tools </dev/null >/dev/null) || {
      WARN_LIST+=("specify init failed; continuing with templates and skill setup")
    }
  fi
else
  WARN_LIST+=("specify CLI not installed; skipped 'specify init' and continued (install spec-kit CLI if needed)")
fi

# Apply GEMINI.md and .specify/memory/constitution.md losslessly
GUIDE_RESET_FLAG="--reset-guide"
apply_template_file() {
  local rel_path="$1"
  local tpl_path="$2"
  local extra_flag="${3:-}"
  local args=(
    "$PY_BIN" "$HELPER" apply-file
    --target-root "$TARGET_DIR"
    --rel-path "$rel_path"
    --template-path "$tpl_path"
    --test-cmd "$TEST_CMD"
    --test-dir "$TEST_DIR"
    --extra-secrets "$EXTRA_SECRETS"
  )
  if [[ "$DRY_RUN" == true ]]; then args+=(--dry-run); fi
  if [[ -n "$GUIDE_RESET_FLAG" ]]; then args+=("$GUIDE_RESET_FLAG"); fi
  if [[ -n "$extra_flag" ]]; then args+=("$extra_flag"); fi

  local out_json=""
  out_json="$("${args[@]}")"
  GUIDE_RESET_FLAG=""

  local st=""
  st="$("$PY_BIN" -c 'import json,sys; print(json.loads(sys.argv[1])["status"])' "$out_json")"
  case "$st" in
    created) CREATED_LIST+=("$rel_path") ;;
    already_applied) APPLIED_LIST+=("$rel_path") ;;
    preserved_needs_merge)
      local prop=""
      prop="$("$PY_BIN" -c 'import json,sys; print(json.loads(sys.argv[1])["proposed"])' "$out_json")"
      MERGE_LIST+=("${rel_path} -> ${prop}") ;;
  esac
}

apply_template_file "GEMINI.md" "${SOURCE_REPO}/templates/GEMINI.md.template"
apply_template_file ".specify/memory/constitution.md" "${SOURCE_REPO}/templates/constitution-tdd.md.template"

# Git pre-commit hook (respecting core.hooksPath)
HOOK_TARGET=""
if [[ "$IS_GIT" == true ]]; then
  LOCAL_HOOKS_PATH=""
  GLOBAL_HOOKS_PATH=""
  LOCAL_HOOKS_PATH="$(git -C "$TARGET_DIR" config --local --get core.hooksPath 2>/dev/null || true)"
  GLOBAL_HOOKS_PATH="$(git -C "$TARGET_DIR" config --global --get core.hooksPath 2>/dev/null || true)"

  if [[ -n "$LOCAL_HOOKS_PATH" || -n "$GLOBAL_HOOKS_PATH" ]]; then
    SCOPE_INFO=""
    if [[ -n "$LOCAL_HOOKS_PATH" ]]; then SCOPE_INFO="local core.hooksPath=${LOCAL_HOOKS_PATH}"; fi
    if [[ -n "$GLOBAL_HOOKS_PATH" ]]; then SCOPE_INFO="${SCOPE_INFO:+${SCOPE_INFO}, }global core.hooksPath=${GLOBAL_HOOKS_PATH}"; fi
    WARN_LIST+=("Detected ${SCOPE_INFO}; .git/hooks/pre-commit was not touched. Merge pre-commit command manually into your hook manager.")
    echo "[info] Detected ${SCOPE_INFO}; skipping .git/hooks/pre-commit creation."
  else
    HOOK_TARGET="${TARGET_DIR}/.git/hooks/pre-commit"
    apply_template_file ".git/hooks/pre-commit" "${SOURCE_REPO}/templates/pre-commit.template" "--executable"
  fi
fi

# Skill placement (--skill-mode copy|symlink|skip) using -L || -e for broken symlinks
SKILL_SRC="${SOURCE_REPO}/.agents/skills/nim-worker"
SKILL_DST="${TARGET_DIR}/.agents/skills/nim-worker"
if [[ "$SKILL_MODE" == "skip" ]]; then
  SKIPPED_LIST+=(".agents/skills/nim-worker (--skill-mode skip)")
elif [[ "$SKILL_MODE" == "symlink" ]]; then
  SAME_LINK=""
  SAME_LINK="$("$PY_BIN" "$HELPER" same-symlink --link-path "$SKILL_DST" --expected-target "$SKILL_SRC")"
  if [[ "$SAME_LINK" == "true" ]]; then
    APPLIED_LIST+=(".agents/skills/nim-worker (symlink)")
  elif [[ -L "$SKILL_DST" || -e "$SKILL_DST" ]]; then
    WARN_LIST+=("Existing path or broken symlink preserved at .agents/skills/nim-worker; inspect manually.")
    MERGE_LIST+=(".agents/skills/nim-worker (existing path/symlink preserved)")
  else
    if [[ "$DRY_RUN" == true ]]; then
      echo "[dry-run] Would symlink $SKILL_SRC -> $SKILL_DST"
    else
      mkdir -p "$(dirname "$SKILL_DST")"
      ln -s "$SKILL_SRC" "$SKILL_DST"
    fi
    CREATED_LIST+=(".agents/skills/nim-worker (symlink)")
  fi
else
  if [[ -L "$SKILL_DST" || -e "$SKILL_DST" ]]; then
    if [[ -d "$SKILL_DST" && ! -L "$SKILL_DST" ]] && diff -qr "$SKILL_SRC" "$SKILL_DST" >/dev/null 2>&1; then
      APPLIED_LIST+=(".agents/skills/nim-worker (copy)")
    else
      WARN_LIST+=("Existing directory or broken symlink preserved at .agents/skills/nim-worker; inspect manually.")
      MERGE_LIST+=(".agents/skills/nim-worker (existing path/symlink preserved)")
    fi
  else
    if [[ "$DRY_RUN" == true ]]; then
      echo "[dry-run] Would copy $SKILL_SRC -> $SKILL_DST"
    else
      mkdir -p "$(dirname "$SKILL_DST")"
      cp -R "$SKILL_SRC" "$SKILL_DST"
    fi
    CREATED_LIST+=(".agents/skills/nim-worker (copy)")
  fi
fi

# .gitignore or .git/info/exclude idempotent marker block
if [[ "$LOCAL_ONLY" == true ]]; then
  if [[ "$IS_GIT" == true ]]; then
    IGN_FILE="${TARGET_DIR}/.git/info/exclude"
    IGN_ARGS=("$PY_BIN" "$HELPER" append-ignore --file "$IGN_FILE" --extra-secrets "$EXTRA_SECRETS")
    if [[ "$DRY_RUN" == true ]]; then IGN_ARGS+=(--dry-run); fi
    IGN_OUT="$("${IGN_ARGS[@]}")"
    IGN_ST="$("$PY_BIN" -c 'import json,sys; print(json.loads(sys.argv[1])["status"])' "$IGN_OUT")"
    if [[ "$IGN_ST" == "already_applied" ]]; then APPLIED_LIST+=(".git/info/exclude"); else CREATED_LIST+=(".git/info/exclude (marker block)"); fi
  fi
else
  IGN_FILE="${TARGET_DIR}/.gitignore"
  IGN_ARGS=("$PY_BIN" "$HELPER" append-ignore --file "$IGN_FILE" --extra-secrets "$EXTRA_SECRETS")
  if [[ "$DRY_RUN" == true ]]; then IGN_ARGS+=(--dry-run); fi
  IGN_OUT="$("${IGN_ARGS[@]}")"
  IGN_ST="$("$PY_BIN" -c 'import json,sys; print(json.loads(sys.argv[1])["status"])' "$IGN_OUT")"
  if [[ "$IGN_ST" == "already_applied" ]]; then APPLIED_LIST+=(".gitignore"); else CREATED_LIST+=(".gitignore (marker block)"); fi
fi

# Key permission check (never reads or prints key value)
KEY_JSON=""
KEY_JSON="$("$PY_BIN" "$HELPER" check-key)"
KEY_ST="$("$PY_BIN" -c 'import json,sys; print(json.loads(sys.argv[1])["status"])' "$KEY_JSON")"
KEY_MSG="$("$PY_BIN" -c 'import json,sys; print(json.loads(sys.argv[1])["message"])' "$KEY_JSON")"
if [[ "$KEY_ST" == "insecure_permissions" || "$KEY_ST" == "missing" ]]; then
  WARN_LIST+=("$KEY_MSG")
fi

# Offline smoke checks (zero API calls)
if [[ "$DRY_RUN" == false ]]; then
  if [[ -n "$HOOK_TARGET" && -f "$HOOK_TARGET" ]]; then
    bash -n "$HOOK_TARGET"
    if [[ ! -x "$HOOK_TARGET" ]]; then
      WARN_LIST+=("pre-commit hook is not executable: $HOOK_TARGET")
    fi
  fi

  if [[ "$SKILL_MODE" != "skip" && -f "${SKILL_DST}/scripts/nim_worker.py" ]]; then
    "$PY_BIN" -m py_compile "${SKILL_DST}/scripts/nim_worker.py"
    PYTHONPATH="${SOURCE_REPO}/src:${PYTHONPATH:-}" "$PY_BIN" -c "import nim_worker.core" >/dev/null
  fi

  if command -v agy >/dev/null 2>&1; then
    AGY_OUT="$(agy mcp list 2>&1 || true)"
    if [[ "$AGY_OUT" != *"nim-worker"* ]]; then
      WARN_LIST+=("Global MCP server 'nim-worker' not found in 'agy mcp list'")
    fi
  else
    WARN_LIST+=("agy CLI not installed; skipped 'agy mcp list' check")
  fi

  if [[ ! -d "${TARGET_DIR}/${TEST_DIR}" ]]; then
    echo "[smoke] Test directory '${TEST_DIR}' has no tests yet — re-verify pre-commit after adding tests."
  fi
fi

# Optional opt-in live smoke check
if [[ "$LIVE_SMOKE" == true && "$DRY_RUN" == false ]]; then
  SKILL_SCRIPT="${SKILL_DST}/scripts/nim_worker.py"
  if [[ ! -f "$SKILL_SCRIPT" ]]; then
    SKILL_SCRIPT="${SOURCE_REPO}/.agents/skills/nim-worker/scripts/nim_worker.py"
  fi
  if ! PYTHONPATH="${SOURCE_REPO}/src:${PYTHONPATH:-}" "$PY_BIN" "$SKILL_SCRIPT" status; then
    echo "Error: --live-smoke failed (existing initialized files were preserved)." >&2
    exit 1
  fi
fi

echo "=== nim-worker init summary (${TARGET_DIR}) ==="
echo "Created / Updated: ${#CREATED_LIST[@]}"
echo "Already Applied:   ${#APPLIED_LIST[@]}"
echo "Preserved (Merge): ${#MERGE_LIST[@]}"
echo "Skipped:           ${#SKIPPED_LIST[@]}"
echo "Warnings:          ${#WARN_LIST[@]}"
for w in "${WARN_LIST[@]:-}"; do
  [[ -n "$w" ]] && echo "  [warn] $w"
done
exit 0
