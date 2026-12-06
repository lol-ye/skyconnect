#!/usr/bin/env bash
# Set up SkyConnect (first run only) and start it. Mac and Linux.
# The Windows version is run.ps1; keep the two in step.
#
#   ./run.sh              # start; creates the database on the first run
#   ./run.sh --reset      # wipe and reseed the database first (use before a demo)
#   ./run.sh --port 5050  # use a different port
#   ./run.sh --dev-login  # enable the development-only "sign in as any role" shortcut at /dev/login
#
# If the script isn't executable, run:  bash run.sh
set -euo pipefail
cd "$(dirname "$0")"

reset=0
dev_login=0
port=5000
while [ $# -gt 0 ]; do
    case "$1" in
        --reset) reset=1 ;;
        --dev-login) dev_login=1 ;;
        --port)
            if [ $# -lt 2 ] || ! [[ "$2" =~ ^[0-9]+$ ]]; then
                echo "--port needs a number, for example: ./run.sh --port 5050" >&2
                exit 2
            fi
            port="$2"
            shift
            ;;
        -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $1 (try ./run.sh --help)" >&2; exit 2 ;;
    esac
    shift
done

venv_python=".venv/bin/python"
# Git Bash on Windows creates the venv's Python under Scripts/ instead.
if [ ! -x "$venv_python" ] && [ -x ".venv/Scripts/python.exe" ]; then
    venv_python=".venv/Scripts/python.exe"
fi
version_check='import sys; sys.exit(0 if sys.version_info[:2] >= (3, 12) else 1)'

# 1. Virtual environment (first run only)
if [ ! -x "$venv_python" ]; then
    base=""
    for candidate in python3.12 python3 python; do
        if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "$version_check" 2>/dev/null; then
            base="$candidate"
            break
        fi
    done
    if [ -z "$base" ]; then
        echo "Python 3.12 or newer was not found. Install Python 3.12 from https://www.python.org/downloads/ and run this script again." >&2
        exit 1
    fi
    echo "Creating the virtual environment in .venv ..."
    "$base" -m venv .venv
    venv_python=".venv/bin/python"
    if [ ! -x "$venv_python" ]; then
        echo "Could not create the virtual environment." >&2
        exit 1
    fi
fi

# 2. Dependencies (only when requirements.txt has changed)
if command -v shasum >/dev/null 2>&1; then
    new_hash="$(shasum -a 256 requirements.txt | cut -d' ' -f1)"
else
    new_hash="$(sha256sum requirements.txt | cut -d' ' -f1)"
fi
hash_file=".venv/requirements.sha256"
old_hash=""
[ -f "$hash_file" ] && old_hash="$(tr -d '[:space:]' < "$hash_file")"
if [ "$new_hash" != "$old_hash" ]; then
    echo "Installing dependencies ..."
    if ! "$venv_python" -m pip install --quiet --disable-pip-version-check -r requirements.txt; then
        echo "Installing dependencies failed. See the messages above." >&2
        exit 1
    fi
    printf '%s\n' "$new_hash" > "$hash_file"
fi

# 3. Database: --reset always reseeds. Otherwise reseed unless a demo is in progress
#    (flights still listed and something already done). Seeding puts SC101 1-2 h from now.
if [ "$reset" -eq 1 ]; then
    if ! "$venv_python" -m flask --app app reset-db; then
        echo "Resetting the database failed. See the messages above." >&2
        exit 1
    fi
elif ! "$venv_python" -m flask --app app ensure-demo-data; then
    echo "Checking the demo data failed. See the messages above." >&2
    exit 1
fi

# 4. Start
echo "Starting SkyConnect at http://127.0.0.1:$port  (press Ctrl+C to stop)"
if [ "$dev_login" -eq 1 ]; then
    echo "Dev sign-in is ON: open http://127.0.0.1:$port/dev/login to sign in as any role."
    export SKYCONNECT_DEV_LOGIN=1
else
    # Never inherit the dev shortcut from the shell. The variable only affects this script's process.
    unset SKYCONNECT_DEV_LOGIN
fi
exec "$venv_python" -m flask --app app run --port "$port"
