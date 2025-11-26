# state.py

from dataclasses import dataclass, field
from typing import List, Set, Tuple

@dataclass
class Task:
    """Represents a single task with text, expression, explanation, and difficulty."""
    text: str
    expr: str
    explain: str
    difficulty: int  # 1, 2, or 3

@dataclass
class TestState:
    """Manages the state of the test, including tasks and progress."""
    tasks: List[Task]
    answered: Set[int] = field(default_factory=set)
    skipped: List[int] = field(default_factory=list)
    mistakes: List[Tuple[Task, float]] = field(default_factory=list)
    correct_count: int = 0
    wrong_count: int = 0
    total_attempts: int = 0
    time_left: int = 0

    def reset(self, new_tasks: List[Task], initial_time: int):
        """Resets the test state with new tasks and initial time."""
        self.tasks = new_tasks
        self.answered = set()
        self.skipped = []
        self.mistakes = []
        self.correct_count = 0
        self.wrong_count = 0
        self.total_attempts = 0
        self.time_left = initial_time