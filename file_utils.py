# file_utils.py

import os
import ast
from typing import List, Union, Tuple

from cryptography.fernet import Fernet
from config import (
    TASKS_DIR,
    ALLOWED_FILE_TYPES,
    KEY_DIR,
    KEY_FILE,
)
from state import Task

# ──────────────────────────────────────────────────────────────
# Ключ шифрования (хранится в отдельной папке keys/)
# ──────────────────────────────────────────────────────────────
os.makedirs(KEY_DIR, exist_ok=True)
KEY_PATH = os.path.join(KEY_DIR, KEY_FILE)

if not os.path.exists(KEY_PATH):
    KEY = Fernet.generate_key()
    with open(KEY_PATH, "wb") as f:
        f.write(KEY)
else:
    with open(KEY_PATH, "rb") as f:
        KEY = f.read()

cipher = Fernet(KEY)


# ──────────────────────────────────────────────────────────────
# Шифрование / дешифрование
# ──────────────────────────────────────────────────────────────
def encode_file(path: str) -> str:
    """Шифрует .txt → .enc и удаляет оригинал."""
    if not path.endswith(".txt") or not os.path.exists(path):
        return None
    data = open(path, "rb").read()
    encrypted = cipher.encrypt(data)
    enc_path = os.path.splitext(path)[0] + ".enc"
    with open(enc_path, "wb") as f:
        f.write(encrypted)
    os.remove(path)
    return enc_path


def decode_file(path: str) -> str:
    """Дешифрует .enc → .txt и удаляет .enc."""
    if not path.endswith(".enc") or not os.path.exists(path):
        return None
    encrypted = open(path, "rb").read()
    try:
        decrypted = cipher.decrypt(encrypted)
    except Exception:
        raise ValueError("Decryption failed")
    txt_path = os.path.splitext(path)[0] + ".txt"
    with open(txt_path, "wb") as f:
        f.write(decrypted)
    os.remove(path)
    return txt_path


def encode_all_txt() -> None:
    """Шифрует все .txt в папке tasks/."""
    for fname in os.listdir(TASKS_DIR):
        if fname.endswith(".txt"):
            encode_file(os.path.join(TASKS_DIR, fname))


def decode_all_enc() -> None:
    """Расшифровывает все .enc в папке tasks/."""
    for fname in os.listdir(TASKS_DIR):
        if fname.endswith(".enc"):
            decode_file(os.path.join(TASKS_DIR, fname))


# ──────────────────────────────────────────────────────────────
# Подготовка и загрузка заданий
# ──────────────────────────────────────────────────────────────
def prepare_tasks(task_file: str) -> str:
    """Если файл .txt — шифруем, затем читаем .enc."""
    if not os.path.exists(task_file) or not any(
        task_file.endswith(ext) for ext in ALLOWED_FILE_TYPES
    ):
        raise FileNotFoundError(f"Invalid file: {task_file}")

    if task_file.endswith(".txt"):
        encode_file(task_file)
        task_file = os.path.splitext(task_file)[0] + ".enc"

    try:
        encrypted = open(task_file, "rb").read()
        return cipher.decrypt(encrypted).decode("utf-8")
    except Exception as e:
        from tkinter import messagebox
        messagebox.showerror(
            "Ошибка ключа шифрования",
            "Файл заданий зашифрован, но ключ не подходит.\n\n"
            "Что делать:\n"
            "1. Закройте программу\n"
            "2. Удалите папку `keys` (в корне проекта)\n"
            "3. Запустите программу заново\n\n"
            "Программа создаст новый ключ и перезашифрует задания."
        )
        raise SystemExit("Неверный ключ шифрования") from e


def repair_content(decoded: str) -> List[Union[str, Tuple[str, str, str]]]:
    """Разбирает строки, отбрасывает мусор, проверяет синтаксис."""
    items: List[Union[str, Tuple[str, str, str]]] = []
    for raw in decoded.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            if line:
                items.append(line)          # заголовок #1, #2, #3
            continue

        parts = line.split(";", 2)
        if len(parts) < 2:
            continue
        text, expr = parts[0].strip(), parts[1].strip()
        explain = parts[2].strip() if len(parts) > 2 else ""

        try:
            ast.parse(expr)
        except SyntaxError:
            continue                        # пропускаем битые выражения
        items.append((text, expr, explain))
    return items


def load_tasks(task_file: str) -> List[Task]:
    """Возвращает список Task, разбитый по уровням сложности."""
    decoded = prepare_tasks(task_file)
    parsed = repair_content(decoded)

    lvl1, lvl2, lvl3 = [], [], []
    current: List[Task] = []
    difficulty = 0

    for item in parsed:
        if isinstance(item, str):               # заголовок #1 / #2 / #3
            if "#1" in item:
                current, difficulty = lvl1, 1
            elif "#2" in item:
                current, difficulty = lvl2, 2
            elif "#3" in item:
                current, difficulty = lvl3, 3
        else:                                   # обычная задача
            if current is not None:
                text, expr, explain = item
                current.append(
                    Task(
                        f"{text} (сложность #{difficulty})",
                        expr,
                        explain,
                        difficulty,
                    )
                )

    return lvl1 + lvl2 + lvl3