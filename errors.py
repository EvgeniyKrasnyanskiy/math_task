# errors.py

import tkinter as tk
from typing import List, Tuple, Callable

from state import Task

def show_mistakes(frame: tk.Frame, mistakes: List[Tuple[Task, float]], restart_callback: Callable, correct_count, tasks, new_test_callback: Callable = None):
    """Displays mistakes in the explain frame with navigation."""
    for widget in frame.winfo_children():
        widget.destroy()

    if not mistakes and correct_count == 0:
        tk.Label(frame, text="Время теста истекло 🕣 \n Ты не отвечал на вопросы", font=("Arial", 16)).pack(pady=20)
        tk.Button(frame, text="Пройти тест заново", font=("Arial", 16), command=restart_callback).pack(pady=10)
        if new_test_callback:
            tk.Button(frame, text="Пройти новый тест", font=("Arial", 16), command=new_test_callback).pack(pady=10)
        return
    if not mistakes and correct_count < len(tasks):
        tk.Label(frame, text="Без ошибок! \n Но ты ответил не на все вопросы ❗️", font=("Arial", 16)).pack(pady=20)
        tk.Button(frame, text="Пройти тест заново", font=("Arial", 16), command=restart_callback).pack(pady=10)
        if new_test_callback:
            tk.Button(frame, text="Пройти новый тест", font=("Arial", 16), command=new_test_callback).pack(pady=10)
        return
    if not mistakes and correct_count >= len(tasks):
        tk.Label(frame, text="Ошибок нет! \n Отличная работа 🎉", font=("Arial", 16)).pack(pady=20)
        tk.Button(frame, text="Пройти тест заново", font=("Arial", 16), command=restart_callback).pack(pady=10)
        if new_test_callback:
            tk.Button(frame, text="Пройти новый тест", font=("Arial", 16), command=new_test_callback).pack(pady=10)
        return

    current_index = tk.IntVar(value=0)

    def update_mistake(index: int):
        for widget in frame.winfo_children():
            widget.destroy()
        if 0 <= index < len(mistakes):
            task, user_ans = mistakes[index]
            # Safe eval for correct answer
            safe_globals = {"__builtins__": {}}
            correct_ans = eval(task.expr, safe_globals, {})
            tk.Label(frame, text=f"Вопрос: {task.text}", font=("Arial", 14), wraplength=650).pack(pady=5)
            tk.Label(frame, text=f"Ваш ответ: {user_ans}", font=("Arial", 14)).pack(pady=5)
            tk.Label(frame, text=f"Правильный ответ: {correct_ans}", font=("Arial", 14)).pack(pady=5)
            tk.Label(frame, text=f"Объяснение: {task.explain}", font=("Arial", 14), wraplength=650).pack(pady=5)

            nav_frame = tk.Frame(frame)
            nav_frame.pack(pady=10)
            prev_button = tk.Button(nav_frame, text="← Назад", font=("Arial", 16), command=lambda: update_mistake(index - 1))
            prev_button.grid(row=0, column=0, padx=5)
            next_button = tk.Button(nav_frame, text="Вперёд →", font=("Arial", 16), command=lambda: update_mistake(index + 1))
            next_button.grid(row=0, column=1, padx=5)
            prev_button.config(state="disabled" if index <= 0 else "normal")
            next_button.config(state="disabled" if index >= len(mistakes) - 1 else "normal")

            tk.Button(frame, text="Пройти тест заново", font=("Arial", 16), command=restart_callback).pack(pady=10)
            if new_test_callback:
                tk.Button(frame, text="Пройти новый тест", font=("Arial", 16), command=new_test_callback).pack(pady=10)

    update_mistake(0)