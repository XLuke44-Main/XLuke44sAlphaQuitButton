#!/bin/bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
INPUT="$ROOT/INPUT/minecraft-a1.1.2_01-client.jar"
OUTPUT="$ROOT/build/XLuke44sAlphaQuitButton-1.0.zip"
CLASSES="$(mktemp -d)"
trap 'rm -rf "$CLASSES"' EXIT

if [[ "$(uname -s)" != "Linux" ]]; then
    echo "Error: this project supports Linux builds only." >&2
    exit 1
fi

if [[ ! -f "$INPUT" ]]; then
    echo "Missing client JAR:" >&2
    echo "  INPUT/minecraft-a1.1.2_01-client.jar" >&2
    echo "Place your legally obtained Minecraft Alpha 1.1.2_01 client JAR there and run ./build.bash again." >&2
    exit 1
fi

if ! command -v javac >/dev/null 2>&1; then
    echo "Error: javac is required (JDK 9 or newer)." >&2
    exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
    echo "Error: python3 is required." >&2
    exit 1
fi

mkdir -p "$ROOT/build"
find "$ROOT/build" -mindepth 1 -maxdepth 1 \
    ! -name "$(basename "$OUTPUT")" -exec rm -rf {} +

javac --release 8 -Xlint:-options -g:none -proc:none -classpath "$INPUT" -d "$CLASSES" \
    "$ROOT/stubs/BaseMod.java" \
    "$ROOT/src/AlphaQuitButtonHooks.java" \
    "$ROOT/src/mod_XLuke44sAlphaQuitButton.java"

python3 "$ROOT/tools/build_mod.py" \
    "$INPUT" \
    "$CLASSES/AlphaQuitButtonHooks.class" \
    "$CLASSES/mod_XLuke44sAlphaQuitButton.class" \
    "$OUTPUT"
