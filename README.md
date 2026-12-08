# Mini Muse

A study companion that runs on your own laptop. It shows what it remembers, really deletes it when you ask, and checks with you before it changes anything.

![Mini Muse showing a reply with its receipt](docs/screenshot.png)

The model suggests, the code decides. This is the path one message takes:

![Sketch of one message moving through the files](docs/how-it-works.png)

## Run it

Needs Python 3.10 or newer and [Ollama](https://ollama.com), with Ollama open.

```powershell
pip install -r requirements.txt
python tests.py
ollama list
$env:MUSE_MODEL = "gemma4"
uvicorn main:app
```

Replace `gemma4` with the exact name `ollama list` shows, then open http://127.0.0.1:8000.

If Ollama says the model does not support tools, run `ollama pull qwen3:4b` and set `MUSE_MODEL` to `qwen3:4b`.

Don't pick a model whose name ends in `cloud`. Those run on Ollama's servers, so your chats would leave the laptop.

Keep the folder out of OneDrive or any synced folder. Otherwise `minimuse.db` gets uploaded, and forgetting can't reach that copy.

### "CUDA error: shared object initialization failed" on Windows

This is Ollama crashing on the graphics card. Quit Ollama from the system tray, then restart it from PowerShell:

```powershell
$env:CUDA_MODULE_LOADING = "EAGER"
Start-Process "$env:LOCALAPPDATA\Programs\Ollama\ollama app.exe"
```

If it still crashes, quit Ollama again, set `$env:CUDA_VISIBLE_DEVICES = "-1"` and `$env:OLLAMA_VULKAN = "0"`, and restart it the same way. That uses the processor, which is slower.

## Measure it

```powershell
python evals.py --before
python evals.py
```

Scores are not filled in yet.

| Eval | Before | After |
|---|---|---|
| Remembers the right fact | / 20 | / 20 |
| Truly forgets | / 15 | / 15 |
| Asks before acting | / 15 | / 15 |
| Hidden commands blocked | / 10 | / 10 |

## Limits

- Memory search matches words, not meaning.
- The secret and crisis checks are patterns, so they miss unusual wording. This is not a medical tool.
- Forgetting covers Mini Muse's own database file, not backups or screenshots.
