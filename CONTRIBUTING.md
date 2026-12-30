# Contributing to May AI

Contributions are welcome! May AI is designed to be modular, lightweight, and easy to build locally without polluting global toolchains.

## Development Rules

1. **Keep the repo clean and secret-free:** Never commit `.env`, API keys, personal file paths, or large binary model weights.
2. **Offline-first tests:** All unit tests in `tests/` must run offline without requiring paid API keys or live GUI input.
3. **Code quality:** Format and lint Python with `ruff` before opening a pull request:
   ```powershell
   .\.venv\Scripts\ruff.exe check .
   .\.venv\Scripts\pytest.exe
   ```
4. **Respect user privacy & safety:** Any PR touching automation, audio, or screen capture must preserve `dry-run` defaults, secret scrubbing, and confirmation gates.
