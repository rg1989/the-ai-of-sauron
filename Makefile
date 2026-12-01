.PHONY: play play-lan stop assets voices check format test

# Plain `make` starts the game, whatever the order of the targets below (it downloaded the art for a while on
# 2026-12-01, when `assets` stood first).
.DEFAULT_GOAL := play

# The art and the music (about 550 MB) from the latest release into art/ and music/: they are not in git, and the
# game cannot start without them. The archive is made by `uv run python -m tools.assets pack`.
ASSETS = https://github.com/rg1989/the-ai-of-sauron/releases/latest/download/art-and-music.tar.gz
assets:
	curl -L --fail $(ASSETS) | tar -xz

# Kokoro's two files (354 MB) from the kokoro-onnx project into data/kokoro/. The game cannot start without the
# voices file: the content check reads it, also with VOICE=off.
KOKORO = https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
voices:
	curl -L --fail --create-dirs -o data/kokoro/kokoro-v1.0.onnx $(KOKORO)/kokoro-v1.0.onnx
	curl -L --fail --create-dirs -o data/kokoro/voices-v1.0.bin $(KOKORO)/voices-v1.0.bin

# `make`: two seats on this Mac (http://localhost:8800 and http://guest.localhost:8800). A game already running on
# the port is stopped when you say yes; another app on it is left alone (game/server/port.py).
play:
	@VOICE=kokoro uv run python -m game

# Friends on the same Wi-Fi too: the server listens beyond this Mac (the lobby's Invite friends shows the address)
play-lan:
	@DM_HOST=0.0.0.0 VOICE=kokoro uv run python -m game

# Stop the game running on its port (DM_PORT, else 8800), even one suspended with Ctrl+Z; never another app
stop:
	@uv run python -m game.server.port

# Everything that must be green before a commit
check: format
	uv run ruff check game tests tools
	npx eslint web/js tests/js tools
	uv run pytest -q
	node --test "tests/js/*.test.mjs"

format:
	uv run ruff format game tests tools
	npx prettier --log-level warn --write "web/**/*.{js,css,html}" "tests/js/**/*.mjs" "tools/**/*.mjs"
