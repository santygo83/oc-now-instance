#!/usr/bin/env bash
# Safety wrapper for any Fluent SDK app in this repo: the only way a Fluent app is built and installed.
#   check                 run the guards only (never builds or installs)
#   build                 compile the app locally and list what an install would send
#   install --approved    build, list, install on the instance in .env, and log it
#   install --approved --no-demo   same, without reloading demo data (a demo-data install RESETS changed demo records)
#   info                  ask the instance about the last install of this app
# Which app and credential are selected by env vars, so one wrapper serves every EPIC:
#   FLUENT_APP=<path>     repo-relative path to the app (default: fluent/hcnis)
#   FLUENT_AUTH=<alias>   now-sdk auth alias (default: pdi-oc)
# Refuses: a credential whose host is not SN_INSTANCE in .env, a production-looking instance, install without --approved, and every other
# command or option (so exec, auth --print and install --reinstall cannot pass through).
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
APP_REL="${FLUENT_APP:-fluent/hcnis}"
APP="$REPO/$APP_REL"
SDK="$APP/node_modules/.bin/now-sdk"
ALIAS="${FLUENT_AUTH:-pdi-oc}"

die() { echo "REFUSED: $*" >&2; exit 1; }

[[ $# -ge 1 ]] || die "usage: check | build | install --approved | info"
CMD="$1"; shift
case "$CMD" in check|build|install|info) ;; *) die "command '$CMD' is not allowed (check, build, install, info)";; esac
APPROVED=0
DEMO=true
for a in "$@"; do
  case "$a" in
    --approved) APPROVED=1 ;;
    --no-demo) DEMO=false ;;
    *) die "option '$a' is not allowed (only --approved, --no-demo)" ;;
  esac
done

[[ -z "${SNOW_ALLOW_PROD:-}" ]] || die "SNOW_ALLOW_PROD is set"
[[ -d "$APP" ]] || die "app not found at '$APP_REL' (set FLUENT_APP)"
[[ -x "$SDK" ]] || die "SDK not installed in $APP_REL (run npm ci there)"

# only the two non-secret settings are read from .env
envval() { grep -E "^$1=" "$REPO/.env" | head -1 | cut -d= -f2- | tr -d '\r' | sed -e 's/^"//' -e 's/"$//'; }
INSTANCE="$(envval SN_INSTANCE)"
PATTERN="$(envval SN_PROD_PATTERN)"; PATTERN="${PATTERN:-prod|prd|production}"
# test overrides are honoured by 'check' only, so they can never lead to a build or an install
if [[ "$CMD" == "check" ]]; then
  INSTANCE="${FLUENT_TEST_INSTANCE:-$INSTANCE}"
  PATTERN="${FLUENT_TEST_PATTERN:-$PATTERN}"
fi
[[ -n "$INSTANCE" ]] || die "SN_INSTANCE is not set in .env"

HOST="$("$SDK" auth --list < /dev/null 2>&1 | awk -v a="[$ALIAS]" 'index($0,a){f=1;next} f && /host *=/{print $3; exit}' | tr -d '\r')"
[[ -n "$HOST" ]] || die "no SDK credential '$ALIAS'"
[[ "$HOST" == "https://$INSTANCE.service-now.com" ]] || die "credential '$ALIAS' points to $HOST, but this folder is for $INSTANCE"
if [[ "$INSTANCE" =~ $PATTERN ]]; then die "'$INSTANCE' looks like production ($PATTERN)"; fi

if [[ "$CMD" == "install" && "$APPROVED" != 1 ]]; then die "install needs --approved (after a person approved the plan)"; fi
echo "guards passed: $ALIAS -> $HOST (app $APP_REL)"
[[ "$CMD" == "check" ]] && exit 0

cd "$APP"
if [[ "$CMD" == "info" ]]; then exec "$SDK" install --info --auth "$ALIAS" < /dev/null; fi

"$SDK" build < /dev/null
python -I "$REPO/tools/dev/fluent_list.py" "$APP"
[[ "$CMD" == "build" ]] && exit 0

APPNAME="$(basename "$APP_REL")"
VERSION="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' package.json | head -1)"
SCOPEID="$(sed -n 's/.*"scopeId": *"\([^"]*\)".*/\1/p' now.config.json | head -1)"
set +e
"$SDK" install --auth "$ALIAS" --demoData "$DEMO" < /dev/null
RC=$?
set -e
printf '{"ts":"%s","instance":"%s","cmd":"fluent.install","table":"sys_app","sys_id":"%s","update_set":"-","summary":"%s %s exit %s","token_fp":"-"}\n' \
  "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$INSTANCE" "$SCOPEID" "$APPNAME" "$VERSION" "$RC" >> "$REPO/.snow/audit.jsonl"
exit "$RC"
