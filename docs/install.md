# Install and run (Windows PowerShell)

You need Windows 10 or 11, about 4 GB of free disk space and 3 GB of free memory.

## Once, while online

1. Install [Ollama](https://ollama.com/download) and [uv](https://docs.astral.sh/uv/).
2. Open PowerShell in the project folder and install the pinned packages:

   ```powershell
   uv sync --frozen --no-dev
   ```

3. Download the two models (about 2.3 GB together):

   ```powershell
   ollama pull llama3.2:1b
   ```

   ```powershell
   ollama pull qwen2.5:1.5b
   ```

## Every time

1. Start the lab's own model server and leave the window open:

   ```powershell
   uv run --frozen --no-dev python -m lab model-server
   ```

2. In a second window, check it, then start the app and open http://127.0.0.1:8601:

   ```powershell
   uv run --frozen --no-dev python -m lab smoke
   ```

   ```powershell
   uv run --frozen --no-dev python -m lab
   ```

Press Ctrl+C in each window to stop.

## Why a separate model server

The lab server listens on `127.0.0.1:11435` with `OLLAMA_NO_CLOUD=1` set for that process only.
Your normal Ollama on port 11434 keeps its own settings, including any cloud models you use.
The lab only ever talks to port 11435 and never falls back to another server or model.

To confirm that cloud features are off, look for `Ollama cloud disabled: true` in the server
window. To confirm that it only listens on this computer:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 11435,8601 | Select-Object LocalAddress,LocalPort
```

Every address shown must be `127.0.0.1`.

## Update, go back or remove

- **Check a package.** Compare this with the line in `SHA256SUMS.txt`:

  ```powershell
  Get-FileHash .\support-desk-lab-0.1.1.zip
  ```

- **Update.** Stop both windows. Unpack the new zip into a new folder, install and run the smoke
  check there. Keep the old folder until it passes.
- **Go back.** Stop both windows and start the old folder again. Nothing is shared between folders.
- **Remove.** Stop both windows and delete the folder. The models stay in Ollama. If nothing else
  uses them, remove them with `ollama rm`.

## When something goes wrong

| What you see | What to do |
| --- | --- |
| "Start the model server with..." | The server window is closed. Run step 1 again. |
| "Download the model first" | Run the `ollama pull` command for that model. |
| "The installed model changed" | A newer download replaced the tested one. It must pass the checks again (`docs/maintenance.md`). |
| Very slow replies | Close heavy programs and let the laptop cool. The lab uses the processor, not the graphics chip, because a hot graphics chip can slow to a crawl. |
| Port 11435 already in use | Another lab server is running. Use it, or close its window. |
