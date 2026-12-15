#!/bin/zsh
set -euo pipefail  # Stop this step on failure; bootstrap continues with the next step.

echo ""
echo "[homebrew] ── Homebrew + Brewfile ──"
echo ""

# Ensure bash is available
echo "[homebrew] Checking for /bin/bash..."
if [ ! -x "/bin/bash" ]; then
  echo "[homebrew] Bash not found. Installing Xcode Command Line Tools..."
  xcode-select --install || true
else
  echo "[homebrew] /bin/bash found."
fi

# Install Homebrew if missing
echo "[homebrew] Checking for Homebrew..."
if ! command -v brew &> /dev/null; then
  echo "[homebrew] Homebrew is not installed. Installing..."
  installer=$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)
  /bin/bash -c "$installer"
  echo "[homebrew] Loading Homebrew into current session..."
  eval "$(/opt/homebrew/bin/brew shellenv)"
else
  echo "[homebrew] Homebrew already installed at $(which brew)."
fi

echo "[homebrew] Running brew update..."
brew update

echo "[homebrew] Running brew doctor..."
brew doctor || echo "[homebrew] WARNING: brew doctor reported issues; continuing."

# Homebrew ignores third-party taps until they are trusted.
echo "[homebrew] Trusting taps listed in the Brewfile..."
grep '^tap ' ~/.Brewfile | cut -d'"' -f2 | xargs brew trust --tap

echo "[homebrew] Running brew bundle --global (Brewfile)..."
brew bundle --global --verbose

echo "[homebrew] Running brew cleanup..."
brew cleanup

echo "[homebrew] Done."
