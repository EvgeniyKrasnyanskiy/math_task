# logic.py

import random
from typing import List
from state import Task
from config import COUNT_ONE, COUNT_TWO, COUNT_THREE

def build_task_list(tasks_one: List[Task], tasks_two: List[Task], tasks_three: List[Task]) -> List[Task]:
    """Builds a randomized list of tasks from each difficulty level."""
    tasks = []
    tasks.extend(random.sample(tasks_one, min(COUNT_ONE, len(tasks_one))))
    tasks.extend(random.sample(tasks_two, min(COUNT_TWO, len(tasks_two))))
    tasks.extend(random.sample(tasks_three, min(COUNT_THREE, len(tasks_three))))
    return tasks