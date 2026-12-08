# Mini Muse

A study companion that runs on your own laptop. It shows what it remembers, really deletes it when you ask, and checks with you before it changes anything.

## Run it

Needs Python 3.11 or newer and [Ollama](https://ollama.com), with Ollama open.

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

## Measure it

```powershell
python evals.py --before
python evals.py
```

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
