"""Finds the part of references/ that answers a customer's question. Works offline; nothing leaves the computer."""

from __future__ import annotations

import math
import re
from pathlib import Path

from .core import t
from .rooms import simple

PLACE = Path(__file__).resolve().parents[2] / "references"
# What customers say -> words the files use. Both sides without accents.
SAME = {
    "den": "light bong", "lights": "den light", "light": "den", "solar": "mat troi", "inverter": "bien tan mat troi", "battery": "pin", "energy": "nang luong dien", "power": "cong suat nguon", "electricity": "tien dien evn",
    "bill": "tien dien evn", "hoa": "tien dien evn", "voice": "giong noi tro ly", "assistant": "tro ly", "nabu": "okay cau goi tro ly giong noi", "mic": "giong noi nghe", "wake": "cau goi danh thuc", "conversation": "tro chuyen truc tiep", "google": "tro ly giong noi", "siri": "tro ly giong noi",
    "router": "ip dia chi mang", "wifi": "wi fi mang", "modem": "router ip mang", "internet": "mang", "offline": "mat ket noi", "disconnected": "mat ket noi", "connect": "ket noi", "password": "mat khau dang nhap", "login": "dang nhap",
    "update": "cap nhat", "upgrade": "cap nhat", "firmware": "rom cap nhat", "flash": "nap rom flasher", "pair": "ghep man ma ghep", "pairing": "ghep man ma ghep", "panel": "man", "code": "ma ghep", "card": "the", "tile": "the", "widget": "the", "layout": "bo cuc xep", "arrange": "sap xep bo cuc", "numbers": "o so", "voltage": "dien ap", "amps": "dong dien", "discharge": "dong xa", "charging": "dong sac",
    "dashboard": "bang dieu khien giao dien", "camera": "hinh", "doorbell": "chuong cua goi camera", "intercom": "nhan goi", "message": "nhan thong bao", "notification": "thong bao", "alarm": "bao dong", "screensaver": "man cho", "clock": "dong ho man cho",
    "backup": "sao luu", "restore": "khoi phuc sao luu", "slow": "cham", "disk": "o dia bo nho", "error": "loi", "failed": "loi", "automation": "tu dong hoa", "blueprint": "ban thiet ke", "room": "phong", "price": "gia tien dien", "lock": "khoa", "pin": "khoa bao tri",
    "empty": "trong khong hien", "missing": "thieu khong hien", "nothing": "trong khong hien", "privacy": "rieng tu", "token": "truy cap", "delete": "xoa", "remove": "go xoa", "mqtt": "broker mosquitto", "zigbee": "zigbee2mqtt mqtt", "black": "den tat man", "dark": "toi",
}
DULL = set("toi ban la co khong cua va thi ma nha cho bi duoc nao sao lam the nay do khi voi mot cai gi o len vao ra di roi nhe a con da dang se muon can giup vi the a the is my i to on in of and it not does do how why what when can with for from".split())


def _words(text: str) -> list:
    return simple(text).split()


def _sections() -> list:
    """(file, heading, text, when to open the file)"""
    rows = []
    for path in sorted(PLACE.glob("*.md")):
        body = path.read_text(encoding="utf-8")
        when = re.search(r"Mở tệp này khi:\s*(.+)", body)
        parts = re.split(r"(?m)^(#{1,3} .+)$", body)
        for heading, text in zip(parts[1::2], parts[2::2]):
            text = re.sub(r"Mở tệp này khi:.+", "", text).strip()
            if len(text) > 60:
                rows.append((path.name, heading.lstrip("# ").strip(), text, when.group(1) if when else ""))
    return rows


def _count(words: list) -> dict:
    """Single words and pairs: 'mat troi' says more than 'mat'."""
    found: dict = {}
    for word in words + [f"{a} {b}" for a, b in zip(words, words[1:])]:
        found[word] = found.get(word, 0) + 1
    return found


def ask(question: str, limit: int = 4) -> dict:
    said = _words(question)
    wanted = {w: 1.0 for w in _count(said) if w not in DULL}
    for word in said:
        for other in _count(_words(SAME.get(word, ""))):
            if other not in DULL:
                wanted.setdefault(other, 0.6)
    rows = _sections()
    texts = [(_count(_words(text)), _count(_words(heading)), _count(_words(name[:-3] + " " + when))) for name, heading, text, when in rows]
    score = [0.0] * len(rows)
    for word, weight in wanted.items():
        holds = sum(1 for row in texts if any(word in part for part in row))
        if not holds:
            continue
        rare = math.log(1 + len(rows) / holds) * weight * (1.8 if " " in word else 1)
        for i, (text, heading, about) in enumerate(texts):
            size = sum(text.values()) / 2
            n = text.get(word, 0)
            score[i] += rare * (n * 2.2 / (n + 1.2 * (0.4 + 0.6 * size / 180)) + 2 * (word in heading) + 1.2 * (word in about))
    for i, row in enumerate(rows):
        same = _same_line(said, row[1] + "\n" + row[2])
        if same:
            score[i] += 60 * same  # the customer copied a message word for word
        elif row[0].startswith("bang-"):
            score[i] *= 0.6  # the lists of messages hold every word there is
    best = sorted(range(len(rows)), key=lambda i: -score[i])[:limit]
    best = [i for i in best if score[i] > max(4.0, score[best[0]] * 0.35)]
    found = [{"file": "references/" + rows[i][0], "section": rows[i][1], "score": round(score[i], 1), "text": _part(rows[i][2], wanted)} for i in best]
    if not found:
        return {"found": [], "say": t("Tôi chưa có sẵn câu trả lời cho việc này.", "I have no ready answer for this."), "next": "references/bang-loi-lumio.md, then the public documentation, then report"}
    return {"found": found}


def _same_line(said: list, text: str) -> float:
    """How much of a copied message is in one line, in the same order; 0 when it is not a copy."""
    if len(said) < 5:
        return 0
    pairs = set(zip(said, said[1:]))
    best = 0.0
    for line in text.splitlines():
        words = _words(line)
        best = max(best, len(pairs & set(zip(words, words[1:]))) / len(pairs))
    return best if best >= 0.75 else 0


def _part(text: str, wanted: dict, most: int = 1800) -> str:
    """A long section (a table of messages) gives only its lines that match best."""
    if len(text) <= most:
        return text
    lines = text.splitlines()
    worth = [sum(w * len(k) for k, w in wanted.items() if f" {k} " in f" {simple(line)} ") for line in lines]
    keep, size = set(), 0
    for i in sorted(range(len(lines)), key=lambda i: -worth[i]):
        if size + len(lines[i]) > most or not worth[i]:
            break
        keep.add(i)
        size += len(lines[i])
    return "\n".join(line for i, line in enumerate(lines) if i in keep) + "\n…"
