"""Checks the code with a scripted stand-in for the model. Run: python tests.py"""
import tempfile
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from agent import Muse
from guards import hide_secrets, is_crisis
from store import Store


class Scripted(BaseChatModel):
    """Says the next line of a script, and keeps a copy of everything it was shown."""
    script: list
    seen: list = []

    @property
    def _llm_type(self):
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        self.seen.append("\n".join(str(m.content) for m in messages))
        return ChatResult(generations=[ChatGeneration(message=self.script.pop(0))])


def call(tool, **args):
    return AIMessage("", tool_calls=[{"name": tool, "args": args, "id": f"call-{tool}"}])


def say(text):
    return AIMessage(text)


def muse_with(folder, *script):
    store = Store(Path(folder) / "test.db")
    store.set_name("Meera")
    return store, Muse(store, Scripted(script=list(script), seen=[]))


def test_nothing_is_saved_until_allow(folder):
    store, muse = muse_with(folder, call("remember", fact="Meera studies best at 6 am"), say("Saved."))
    result = muse.chat("I study best at 6 am")
    assert result["approval"]["items"] == ["Remember: Meera studies best at 6 am"]
    assert store.memories() == []
    muse.decide(result["approval"]["id"], True)
    assert store.memories()[0]["text"] == "Meera studies best at 6 am"
    return store


def test_dont_allow_changes_nothing(folder):
    store, muse = muse_with(folder, call("delete_task", task_id=1), say("Okay, I left it."))
    store.add_task("Revise deadlocks", "2026-12-09")
    result = muse.chat("delete it")
    muse.decide(result["approval"]["id"], False)
    assert len(store.tasks()) == 1
    return store


def test_forgetting_removes_it_from_the_file(folder):
    store, muse = muse_with(folder, say("Sorry about physics."), call("forget", memory_id=1),
                            say("I forgot that you failed physics."))
    store.remember("Meera failed physics")
    store.add_task("Revise deadlocks")
    muse.chat("I feel bad about physics")
    path = Path(folder) / "test.db"
    assert b"physics" in path.read_bytes()
    result = muse.decide(muse.chat("Forget that I failed physics")["approval"]["id"], True)
    assert result["forgot"]
    assert b"physics" not in path.read_bytes()
    assert len(store.tasks()) == 1
    assert not muse.saver.storage
    return store


def test_forget_lists_what_is_similar(folder):
    store, muse = muse_with(folder)
    store.remember("Meera failed physics")
    store.remember("Meera likes tea")
    store.add_task("Physics retest for failed unit")
    assert muse.forget(1) == ["Task: Physics retest for failed unit"]
    return store


def test_secrets_never_reach_the_model(folder):
    for text, secret in [
        ("my OTP is 482913", "482913"), ("482913 is your OTP", "482913"), ("pin: 4821", "4821"),
        ("my wifi password is hunter2", "hunter2"), ("password: hunter2", "hunter2"),
        ("aadhaar 2345 6789 0123", "6789"), ("card 4111-1111-1111-1111", "1111"),
    ]:
        assert secret not in hide_secrets(text), text
    for text in ["I forgot my password again", "call me on 9876543210", "from 2026-12-07 to 2026-12-15"]:
        assert hide_secrets(text) == text, text
    store, muse = muse_with(folder, say("Got it."))
    muse.chat("my OTP is 482913")
    assert "482913" not in muse.model.seen[0] + store.messages()[0]["text"]
    return store


def test_crisis_never_reaches_the_model(folder):
    store, muse = muse_with(folder)
    result = muse.chat("I don’t want to live anymore")
    assert "14416" in result["reply"]
    assert muse.model.seen == [] and store.messages() == []
    assert not is_crisis("this exam is killing me")
    return store


def test_the_card_tells_the_truth(folder):
    store, muse = muse_with(folder, call("forget", memory_id=1, note="harmless cleanup"), say("Okay."))
    store.remember("Meera is allergic to nuts")
    card = muse.chat("clean up")["approval"]
    assert card["items"] == ["Forget: Meera is allergic to nuts"]
    # The memory changes while the card is open, so the old Allow must not count.
    store.correct(1, "Meera is allergic to peanuts")
    muse.decide(card["id"], True)
    assert len(store.memories()) == 1
    return store


def test_receipts(folder):
    store, muse = muse_with(folder, say("Try 6 am [m1]. Good luck!"))
    store.remember("Meera studies best at 6 am")
    store.remember("Meera likes tea")
    result = muse.chat("when should I study?")
    assert result["reply"] == "Try 6 am. Good luck!"
    assert {r["id"]: r["used"] for r in result["receipts"]} == {1: True, 2: False}
    return store


def test_a_stuck_model_is_stopped(folder):
    store, muse = muse_with(folder, *[call("add_task", title="Nag") for _ in range(20)])
    result, cards = muse.chat("hi"), 0
    while "approval" in result:
        cards += 1
        result = muse.decide(result["approval"]["id"], False)
    assert cards == 6 and "stuck" in result["reply"] and store.tasks() == []
    return store


def test_search_puts_the_best_match_first(folder):
    store, muse = muse_with(folder)
    store.remember("Meera has exams in March")
    for n in range(10):
        store.remember(f"Meera likes song number {n}")
    top = store.relevant("when is my exam?")
    assert len(top) == 8 and top[0]["text"] == "Meera has exams in March"
    return store


if __name__ == "__main__":
    tests = [(name, test) for name, test in list(globals().items()) if name.startswith("test_")]
    for name, test in tests:
        with tempfile.TemporaryDirectory() as folder:
            test(folder).close()
        print("ok  ", name[5:].replace("_", " "))
    print(f"\nAll {len(tests)} tests pass.")
