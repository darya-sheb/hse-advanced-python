from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class LogEntry:
    ip: str
    ts: datetime
    method: str
    path: str
    status: int
    bytes_sent: Optional[int]
    request_time_s: Optional[float]

    def to_string(self) -> str:
        bytes_str = str(self.bytes_sent) if self.bytes_sent is not None else "-"
        rt_str = f" rt={self.request_time_s}" if self.request_time_s is not None else ""
        return f"{self.ts.isoformat()} {self.ip} {self.method} {self.path} {self.status} {bytes_str}{rt_str}"
