from typing import List
from .model import LogEntry
from pathlib import Path
from .parser import parse_log
import sys


def read_logs_file(path: str) -> List[LogEntry]:
    path_check = Path(path)
    if not path_check.exists():
        raise FileNotFoundError(f"File {path} is not exist")

    log_entries = []
    with open(path) as file:
        for line in file:
            log_entry = parse_log(line)
            if log_entry is not None:
                log_entries.append(log_entry)
    return log_entries
