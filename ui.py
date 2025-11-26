# ui.py

import tkinter as tk
from tkinter import messagebox, filedialog, ttk
from datetime import datetime
import os
import sys
import psutil
import atexit

from config import TASKS_DIR, RESULTS_DIR, LOCK_FILE, INITIAL_TIME, ALLOWED_FILE_TYPES, SELECT_TIME, SMILE_TIME, \
    WHITE_TIME
from file_utils import load_tasks, encode_all_txt, decode_all_enc
from logic import build_task_list
from state import TestState, Task
from errors import show_mistakes

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Математический тест")
        self.geometry("700x400")
        self.center_window()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        atexit.register(self.remove_lock_file)

        self.task_file = os.path.join(TASKS_DIR, "tasks.txt")
        # После шифрования проверяем, существует ли .enc вместо .txt
        enc_file = os.path.splitext(self.task_file)[0] + ".enc"
        if not os.path.exists(self.task_file) and os.path.exists(enc_file):
            self.task_file = enc_file

        self.state = TestState([], INITIAL_TIME)
        self.timer_id = None
        self.current_task_index = 0
        self.current_task: Task = None
        self.result_filename = self.generate_result_filename()

        self.setup_ui()
        self.load_and_start_test()

    def center_window(self):
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw // 2) - (700 // 2)
        y = (sh // 2) - (400 // 2)
        self.geometry(f"700x400+{x}+{y}")

    def setup_ui(self):
        self.service_frame = tk.Frame(self)
        tk.Label(self.service_frame, text="Для смены набора задач нажмите «Выбор».\nДля расшифровки файлов нажмите «Decrypt».",
                 font=("Arial", 10)).pack(side="left", padx=5)
        tk.Button(self.service_frame, text="Выбор", command=self.choose_file).pack(side="left", padx=5)
        tk.Button(self.service_frame, text="Decrypt", command=self.decrypt_and_exit).pack(side="left", padx=5)
        self.service_frame.pack(side="bottom", pady=5)
        self.after(SELECT_TIME, self.service_frame.pack_forget)

        self.test_frame = tk.Frame(self)
        self.stats_frame = tk.Frame(self)
        self.explain_frame = tk.Frame(self)

        # Test frame widgets
        self.task_label = tk.Label(self.test_frame, text="", wraplength=650, font=("Arial", 16))
        self.result_label = tk.Label(self.test_frame, text="", font=("Arial", 14))
        self.smile_label = tk.Label(self.test_frame, text="", font=("Arial", 40))
        self.remaining_label = tk.Label(self.test_frame, text="", font=("Arial", 14))
        self.timer_label = tk.Label(self.test_frame, text="", font=("Arial", 14))
        self.progress_bar = ttk.Progressbar(self.test_frame, orient="horizontal", length=300, mode="determinate")

        self.input_frame = tk.Frame(self.test_frame)
        self.entry = tk.Entry(self.input_frame, font=("Arial", 16))
        self.check_button = tk.Button(self.input_frame, text="Ответить", font=("Arial", 14), command=self.check_answer)
        self.skip_button = tk.Button(self.input_frame, text="Пока пропустить", font=("Arial", 14), command=self.skip_question)
        self.entry.bind("<Return>", lambda event: self.check_answer())

        self.entry.grid(row=0, column=0, padx=5)
        self.check_button.grid(row=0, column=1, padx=5)
        self.skip_button.grid(row=0, column=2, padx=5)

        self.task_label.pack(pady=10)
        self.result_label.pack(pady=5)
        self.smile_label.pack(pady=5)
        self.remaining_label.pack(pady=5)
        self.timer_label.pack(pady=5)
        self.progress_bar.pack(pady=5)
        self.input_frame.pack(pady=10)

    def switch_to_frame(self, frame: tk.Frame):
        self.test_frame.pack_forget()
        self.stats_frame.pack_forget()
        self.explain_frame.pack_forget()
        frame.pack(fill="both", expand=True)

    def load_and_start_test(self):
        try:
            self.config(cursor="watch")
            all_tasks = load_tasks(self.task_file)
            tasks_one = [t for t in all_tasks if t.difficulty == 1]
            tasks_two = [t for t in all_tasks if t.difficulty == 2]
            tasks_three = [t for t in all_tasks if t.difficulty == 3]
            selected_tasks = build_task_list(tasks_one, tasks_two, tasks_three)
            self.state.reset(selected_tasks, INITIAL_TIME)
            self.switch_to_frame(self.test_frame)
            self.update_remaining()
            self.next_task()
            self.update_timer()
            self.entry.focus_set()
        except SystemExit:
            self.destroy()  # Закрываем окно
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Ошибка", f"Не удалось загрузить задания:\n{e}")
        finally:
            self.config(cursor="")

    def update_remaining(self):
        remaining = len(self.state.tasks) - len(self.state.answered)
        self.remaining_label.config(text=f"Осталось вопросов: {remaining}")
        if self.state.tasks:
            self.progress_bar['value'] = (len(self.state.answered) / len(self.state.tasks)) * 100

    def next_task(self):
        if len(self.state.answered) >= len(self.state.tasks):
            self.show_statistics_then_explanations()
            return
        while self.current_task_index < len(self.state.tasks) and self.current_task_index in self.state.answered:
            self.current_task_index += 1
        if self.current_task_index >= len(self.state.tasks):
            if self.state.skipped:
                self.current_task_index = self.state.skipped.pop(0)
            else:
                self.show_statistics_then_explanations()
                return
        self.current_task = self.state.tasks[self.current_task_index]
        color = {1: "green", 2: "blue", 3: "red"}.get(self.current_task.difficulty, "black")
        # color = {
        #     1: "#2ecc71",  # зелёный
        #     2: "#3498db",  # синий
        #     3: "#e74c3c",  # красный
        # }.get(self.current_task.difficulty, "black")

        self.task_label.config(text=self.current_task.text, fg=color)
        self.entry.delete(0, tk.END)
        self.result_label.config(text="")

    def check_answer(self):
        if not self.current_task:
            return
        user_answer = self.entry.get().strip().replace(",", ".")
        if not user_answer:
            self.result_label.config(text="Введите ответ!")
            return
        import re
        if not re.match(r'^-?\d*\.?\d+$', user_answer):
            self.result_label.config(text="Нужно ввести только число.")
            return
        user_value = float(user_answer)
        self.state.total_attempts += 1
        safe_globals = {"__builtins__": {}, "abs": abs, "pow": pow, "math": __import__("math")}  # Add necessary functions/modules
        try:
            correct_value = eval(self.current_task.expr, safe_globals, {})
        except Exception as e:
            self.result_label.config(text=f"Ошибка в выражении задачи: {str(e)}")
            return
        if abs(user_value - correct_value) < 1e-6:
            self.state.correct_count += 1
            self.show_temp_smile("😊", "green")
        else:
            self.state.wrong_count += 1
            self.show_temp_smile("😞", "red")
            self.state.mistakes.append((self.current_task, user_value))
        self.state.answered.add(self.current_task_index)
        self.update_remaining()
        self.current_task_index += 1
        self.after(WHITE_TIME, self.next_task)

    def skip_question(self):
        if self.current_task and self.current_task_index not in self.state.answered and self.current_task_index not in self.state.skipped:
            self.state.skipped.append(self.current_task_index)
        self.current_task_index += 1
        self.next_task()

    def show_temp_smile(self, smile, color):
        self.smile_label.config(text=smile, fg=color)
        self.after(SMILE_TIME, lambda: self.smile_label.config(text=""))

    def update_timer(self):
        if len(self.state.tasks) == 0 or self.state.time_left <= 0:
            self.show_statistics_then_explanations()
            return
        if len(self.state.answered) < len(self.state.tasks):
            mins, secs = divmod(self.state.time_left, 60)
            self.timer_label.config(text=f"Осталось времени: {mins:02}:{secs:02}")
            self.state.time_left -= 1
            self.timer_id = self.after(1000, self.update_timer)
        else:
            self.show_statistics_then_explanations()

    def show_statistics_then_explanations(self):
        if self.timer_id:
            self.after_cancel(self.timer_id)
            self.timer_id = None
        self.switch_to_frame(self.stats_frame)
        for w in self.stats_frame.winfo_children():
            w.destroy()
        percent = round((self.state.correct_count / len(self.state.tasks)) * 100, 1) if self.state.tasks else 0
        grade = 2 if percent < 50 else 3 if percent < 70 else 4 if percent < 90 else 5
        tk.Label(self.stats_frame, text="Статистика", font=("Arial", 18, "bold")).pack(pady=10)
        tk.Label(self.stats_frame, text=f"Правильных ответов: {self.state.correct_count} из {len(self.state.tasks)} ({percent}% → оценка {grade})", font=("Arial", 14)).pack(pady=5)
        tk.Label(self.stats_frame, text=f"Неправильных ответов: {self.state.wrong_count}", font=("Arial", 14)).pack(pady=5)
        tk.Label(self.stats_frame, text=f"Всего попыток: {self.state.total_attempts}", font=("Arial", 14)).pack(pady=5)
        tk.Button(self.stats_frame, text="Перейти к разбору ошибок", font=("Arial", 14), command=self.show_explanations).pack(pady=20)

        self.save_results(percent, grade)

    def show_explanations(self):
        self.switch_to_frame(self.explain_frame)
        show_mistakes(self.explain_frame, self.state.mistakes, self.restart_test, self.state.correct_count, self.state.tasks)

    def restart_test(self):
        self.current_task_index = 0
        self.current_task = None
        self.state.reset(self.state.tasks, INITIAL_TIME)
        self.switch_to_frame(self.test_frame)
        self.update_remaining()
        self.next_task()
        self.update_timer()
        self.entry.focus_set()

    def choose_file(self):
        filename = filedialog.askopenfilename(title="Выберите файл с вопросами", initialdir=TASKS_DIR, filetypes=[("Tasks", "*.txt *.enc")])
        if filename and any(filename.endswith(ext) for ext in ALLOWED_FILE_TYPES):
            self.task_file = filename
            messagebox.showinfo("Выбор файла", f"Выбран файл: {filename}\nТест будет перезапущен.")
        tk.Label(self.stats_frame, text=f"Всего попыток: {self.state.total_attempts}", font=("Arial", 14)).pack(pady=5)
        tk.Button(self.stats_frame, text="Перейти к разбору ошибок", font=("Arial", 14), command=self.show_explanations).pack(pady=20)

        self.save_results(percent, grade)

    def show_explanations(self):
        self.switch_to_frame(self.explain_frame)
        show_mistakes(self.explain_frame, self.state.mistakes, self.restart_test, self.state.correct_count, self.state.tasks)

    def restart_test(self):
        self.current_task_index = 0
        self.current_task = None
        self.state.reset(self.state.tasks, INITIAL_TIME)
        self.switch_to_frame(self.test_frame)
        tk.Label(self.stats_frame, text=f"Всего попыток: {self.state.total_attempts}", font=("Arial", 14)).pack(pady=5)
        tk.Button(self.stats_frame, text="Перейти к разбору ошибок", font=("Arial", 14), command=self.show_explanations).pack(pady=20)

        self.save_results(percent, grade)

    def show_explanations(self):
        self.switch_to_frame(self.explain_frame)
        show_mistakes(self.explain_frame, self.state.mistakes, self.restart_test, self.state.correct_count, self.state.tasks, self.start_new_test)

    def restart_test(self):
        self.current_task_index = 0
        self.current_task = None
        self.state.reset(self.state.tasks, INITIAL_TIME)
        self.switch_to_frame(self.test_frame)
        self.update_remaining()
        self.next_task()
        self.update_timer()
        self.entry.focus_set()

    def start_new_test(self):
        """Restart the application to generate new questions."""
        if self.timer_id:
            self.after_cancel(self.timer_id)
        self.remove_lock_file()
        self.destroy()
        # Create a new instance of the app
        new_app = App()
        new_app.mainloop()

    def choose_file(self):
        filename = filedialog.askopenfilename(title="Выберите файл с вопросами", initialdir=TASKS_DIR, filetypes=[("Tasks", "*.txt *.enc")])
        if filename and any(filename.endswith(ext) for ext in ALLOWED_FILE_TYPES):
            self.task_file = filename
            messagebox.showinfo("Выбор файла", f"Выбран файл: {filename}\nТест будет перезапущен.")
            if self.timer_id:
                self.after_cancel(self.timer_id)
            self.load_and_start_test()

    def decrypt_and_exit(self):
        decode_all_enc()
        messagebox.showinfo("Готово", "Все файлы расшифрованы.")
        self.on_closing()

    def generate_result_filename(self):
        os.makedirs(RESULTS_DIR, exist_ok=True)
        return os.path.join(RESULTS_DIR, f"result_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt")

    def save_results(self, percent: float, grade: int):
        with open(self.result_filename, "a", encoding="utf-8") as f:
            f.write("=== Результаты теста ===\n")
            f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Всего вопросов: {len(self.state.tasks)}\n")
            f.write(f"Правильных: {self.state.correct_count}\n")
            f.write(f"Неправильных: {self.state.wrong_count}\n")
            f.write(f"Пропущенных: {len(self.state.skipped)}\n")
            mins, secs = divmod(INITIAL_TIME - self.state.time_left, 60)
            f.write(f"Время: {mins:02}:{secs:02}\n")
            f.write(f"Процент: {percent}% → оценка {grade}\n\n")
            if self.state.mistakes:
                f.write("=== Ошибки ===\n")
                for task, ans in self.state.mistakes:
                    safe_globals = {"__builtins__": {}}
                    correct = eval(task.expr, safe_globals, {})
                    ans_str = int(ans) if ans.is_integer() else ans
                    f.write(f"Вопрос: {task.text}\n")
                    f.write(f"Ваш ответ: {ans_str}\n")
                    f.write(f"Правильный ответ: {correct}\n")
                    f.write(f"Объяснение: {task.explain}\n\n")
            else:
                f.write("Ошибок нет! Отличная работа 🎉\n")

    def on_closing(self):
        if self.timer_id:
            self.after_cancel(self.timer_id)
        self.save_results(0, 0)  # Save partial results if closing early
        self.remove_lock_file()
        self.destroy()

    def remove_lock_file(self):
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)

def check_single_instance():
    if os.path.exists(LOCK_FILE):
        with open(LOCK_FILE, "r") as f:
            pid = int(f.read().strip())
        if psutil.pid_exists(pid):
            print("Приложение уже запущено.")
            sys.exit(0)
    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))

def start_app():
    check_single_instance()
    encode_all_txt()
    app = App()
    app.mainloop()