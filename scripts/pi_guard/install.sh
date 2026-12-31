#!/bin/sh
# First install only. Never replace an existing Pi binary or user launcher.
set -eu
umask 077
src=$(CDPATH='' cd "$(dirname "$0")" && pwd)
dest="$HOME/.local/share/pi-guard"
link="$HOME/.local/bin/pi"
test ! -e "$link" && test ! -L "$link" || { echo "Already exists: $link" >&2; exit 1; }
test "$(shasum -a 256 "$1" | cut -d ' ' -f 1)" = 523df1f541b880c09a5464d01462f120516a593165528ded839f7dcfeee913c9
mkdir -p "$HOME/.local/bin" "$HOME/.local/share"
mkdir "$dest"
for f in ask.py check.cjs cloud.py gateway.py guide.md launch.py local.exs mix; do
  cp "$src/$f" "$dest/$f"
done
cp "$1" "$dest/safehouse.sh"
chmod 700 "$dest/launch.py"
ln -s "$dest/launch.py" "$link"
