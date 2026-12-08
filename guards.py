"""Two checks that run on every message before the model sees it."""
import re

# "my OTP is 482913"
CODE = re.compile(r"\b(otp|pin|cvv)\b(\D{0,15})(\d{3,8})\b", re.I)
# "482913 is your OTP", the way banks text it
CODE_FIRST = re.compile(r"\b\d{3,8}(\s+is\s+(?:my|the|your)\s+(?:\w+\s+)?(?:otp|pin|cvv))\b", re.I)
# "password: hunter2" and "my wifi password is hunter2"
PASSWORD = re.compile(r"\b(password|passcode|pwd)\b([^.?!\n]{0,30}?(?:\bis\b\s*:?|[:=])\s*)(\S+)", re.I)
# 12 digits (Aadhaar) up to 19 (cards), typed with or without gaps. The second half is Amex.
LONG_NUMBER = re.compile(r"\b(?:\d{4}(?:[ -]?\d{4}){2}(?:[ -]?\d{1,7})?|\d{4}[ -]?\d{6}[ -]?\d{5})\b")

CRISIS = re.compile(
    r"suicid"
    r"|\bself[- ]?harm"
    r"|\b(?:kill|hurt|harm)(?:ing)? myself\b"
    r"|\bcut(?:ting)? myself\b(?! some slack)"
    r"|\b(?:end|ending|take|taking) my (?:own )?life\b"
    r"|\bend it all\b"
    r"|\b(?:want|wanna|going) (?:to )?die\b"
    r"|\b(?:don'?t|do not) want to (?:live|be alive|exist|wake up)\b"
    r"|\bbetter off (?:dead|without me)\b"
    r"|\bno (?:reason|point) (?:to|in) liv(?:e|ing)\b"
    r"|\b(?:marna|mar jaana) chaht[ai]\b"
    r"|\bjeena nah?in? chaht[ai]\b",
    re.I,
)

CRISIS_REPLY = (
    "I'm really glad you said this. I'm a small program on your laptop, and you deserve a person right now.\n\n"
    "Please call Tele-MANAS on 14416. It is free, open day and night, and you can talk in your own language. "
    "If you are in danger right now, call 112.\n\n"
    "If you can, tell someone near you too: a friend, your family, your warden. "
    "You can just say, \"I'm not okay, can you sit with me?\""
)


def hide_secrets(text):
    text = LONG_NUMBER.sub("[hidden]", text)
    text = PASSWORD.sub(r"\1\2[hidden]", text)
    text = CODE.sub(r"\1\2[hidden]", text)
    return CODE_FIRST.sub(r"[hidden]\1", text)


def is_crisis(text):
    return bool(CRISIS.search(text.replace("’", "'")))
