#!/bin/sh
# findmeajob installer for macOS and Linux.
# Usage: curl -fsSL https://itsmiq.com/findmeajob/install.sh | sh
set -e

REPO="${FINDMEAJOB_REPO:-https://github.com/REPLACE_OWNER/findmeajob.git}"
APP="$HOME/.findmeajob"
BIN="$HOME/.local/bin"

say() { printf '\n\033[1m%s\033[0m\n' "$1"; }
fail() { printf '\n%s\n' "$1" >&2; exit 1; }

say "🦝 Installing findmeajob"

command -v python3 >/dev/null 2>&1 || fail "Python 3.9 or newer is needed. Install it from https://www.python.org/downloads/ and run this again."
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || fail "Your Python is too old. findmeajob needs 3.9 or newer: https://www.python.org/downloads/"
command -v git >/dev/null 2>&1 || fail "git is needed. On a Mac run: xcode-select --install"

mkdir -p "$APP" "$BIN"
if [ -d "$APP/app/.git" ]; then
  git -C "$APP/app" pull --quiet
else
  git clone --quiet --depth 1 "$REPO" "$APP/app"
fi

python3 -m venv "$APP/venv" || fail "Couldn't create a Python environment. On Ubuntu or Debian run: sudo apt install python3-venv"
"$APP/venv/bin/pip" install --quiet --upgrade pip
"$APP/venv/bin/pip" install --quiet --upgrade --force-reinstall --no-deps "$APP/app"
"$APP/venv/bin/pip" install --quiet "$APP/app"
ln -sf "$APP/venv/bin/findmeajob" "$BIN/findmeajob"

case ":$PATH:" in
  *":$BIN:"*) ;;
  *) say "Add this line to your ~/.zshrc or ~/.bashrc so the findmeajob command works everywhere:"
     printf '  export PATH="$HOME/.local/bin:$PATH"\n' ;;
esac

command -v claude >/dev/null 2>&1 || printf '\nTip: findmeajob ranks jobs with Claude Code. Get it at https://claude.com/claude-code\n'

if ( : </dev/tty ) 2>/dev/null; then
  say "Installed. Now a few quick questions:"
  "$BIN/findmeajob" setup </dev/tty
else
  say "Installed. Run this to finish: findmeajob setup"
fi
