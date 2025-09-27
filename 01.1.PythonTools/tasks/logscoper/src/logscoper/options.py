from .model import LogEntry
from datetime import datetime
from typing import List, Optional
import re


def parse_time(time: str) -> datetime:
    if (':' in time.split('T')[-1]) and ('+' not in time) and ('Z' not in time):
        time += '+00:00'
    elif time.endswith('Z'):
        time = time[:-1] + '+00:00'
    return datetime.fromisoformat(time)


def match_since(entry: LogEntry, time_request: str) -> bool:
    return entry.ts >= parse_time(time_request)


def match_until(entry: LogEntry, time_request: str) -> bool:
    return entry.ts < parse_time(time_request)


def match_status(entry: LogEntry, statuses_request: str) -> bool:
    statuses = statuses_request.split(',')
    parse_statuses = []
    for status in statuses:
        if status.endswith('x'):
            if int(status[:-2]) * 100 <= entry.status < (int(status[:-2]) + 1) * 100:
                return True
        else:
            if entry.status == int(status):
                return True
    return False


def match_grep(entry: LogEntry, grep_request: str) -> bool:
    return re.search(grep_request, entry.path) is not None


def filter_options(entries: List[LogEntry],
                   since: Optional[str],
                   until: Optional[str],
                   status: Optional[str],
                   grep: Optional[str]) -> List[LogEntry]:
    result = []
    functions = [match_since, match_until, match_status, match_grep]
    args = [since, until, status, grep]
    for entry in entries:
        if all(functions[i](entry, args[i]) for i in range(4) if args[i] is not None):
            result.append(entry)
    return result
