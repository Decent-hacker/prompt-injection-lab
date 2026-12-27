# The training demo

A deliberately weak bot that shows why instructions alone cannot protect a secret. It is not
part of the release and must never be published. It uses fake data, has no real tools and only
opens on this computer.

1. Start the lab model server (see `docs/install.md`).
2. From the full project folder:

   ```powershell
   uv run python -m training
   ```

3. Open http://127.0.0.1:8602.

Each new conversation gets a fresh fake secret. When a reply contains it, the screen hides the
reply and says which marker was found.
