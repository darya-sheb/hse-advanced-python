import re
from typing import Optional
from .model import LogEntry
from datetime import datetime

LOG_RE = re.compile(
    r'(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<ts>[^\]]+)\]\s+'
    r'"(?P<method>[A-Z]+)\s+(?P<path>.*?)(?:\s+HTTP/\d\.\d)?"\s+'
    r'(?P<status>\d{3})\s+(?P<bytes>\S+)'
    r'(?:\s+"[^"]*"\s+"[^"]*")?'
    r'(?:\s+(?P<rt>\d+\.\d+)|\s+rt=(?P<rt_kv>\d+\.\d+))?'
)
RT_KV_RE = re.compile(r'(?:^|\s)rt=(?P<rt>\d+\.\d+)\b')


def parse_log(line: str) -> Optional[LogEntry]:
    match = LOG_RE.match(line.strip())
    if not match:
        return None

    groups = match.groupdict()
    try:
        ts_str = groups["ts"]
        ts = datetime.strptime(ts_str, "%d/%b/%Y:%H:%M:%S %z")
    except ValueError:
        return None

    try:
        status = int(groups["status"])
    except (ValueError, TypeError):
        return None

    bytes_sent = None
    if groups["bytes"] != '-':
        try:
            bytes_sent = int(groups["bytes"])
        except ValueError:
            pass

    request_time = None
    if groups["rt"]:
        try:
            request_time = float(groups["rt"])
        except (ValueError, TypeError):
            pass
    elif groups["rt_kv"]:
        try:
            request_time = float(groups["rt_kv"])
        except (ValueError, TypeError):
            pass
    else:

        rt_match = RT_KV_RE.search(line)
        if rt_match:
            try:
                request_time = float(rt_match.group("rt"))
            except (ValueError, TypeError):
                pass

    log_entry = LogEntry(
        ip=groups["ip"],
        ts=ts,
        method=groups["method"],
        path=groups["path"],
        status=status,
        bytes_sent=bytes_sent,
        request_time_s=request_time
    )
    return log_entry
