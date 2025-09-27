from __future__ import annotations
import argparse
import sys
from typing import Optional, DefaultDict
from .reader import read_logs_file
from .options import filter_options
from collections import defaultdict
import json


def cmd_stats(args: argparse.Namespace) -> int:
    try:
        entries = read_logs_file(args.path)
    except FileNotFoundError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

    try:
        filtered_entries = filter_options(entries, args.since, args.until, args.status, args.grep)
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        sys.exit(1)

    total = len(filtered_entries)

    status_count: DefaultDict[int, int] = defaultdict(int)
    paths_count: DefaultDict[str, int] = defaultdict(int)
    rt_sum = 0.0

    rt_avg_ms = None
    rt_exists = []
    for i in range(1, total + 1):
        entry = filtered_entries[i - 1]
        status_count[entry.status] += 1
        paths_count[entry.path] += 1

        if entry.request_time_s is not None:
            rt_sum += entry.request_time_s
            rt_exists.append(entry)

    if len(rt_exists) > 0:
        rt_sum *= 1000
        rt_avg_ms = rt_sum / len(rt_exists)

    rt_exists.sort(key=lambda entry: entry.request_time_s or 0)
    rt_p95_cnt = int(0.95 * len(rt_exists))
    rt_p99_cnt = int(0.99 * len(rt_exists))
    rt_p95_ms = None
    rt_p99_ms = None
    if rt_exists:
        p95_entry = rt_exists[rt_p95_cnt]
        if p95_entry.request_time_s is not None:
            rt_p95_ms = p95_entry.request_time_s * 1000
        p99_entry = rt_exists[rt_p99_cnt]
        if p99_entry.request_time_s is not None:
            rt_p99_ms = p99_entry.request_time_s * 1000

    status_count_dict = dict(sorted(status_count.items()))
    sorted_paths_count = sorted(paths_count.items(), key=lambda x: x[1], reverse=True)
    top_paths = sorted_paths_count[:args.top]

    if args.json:
        result = {
            "total": total,
            "status": status_count_dict,
            "rt_avg_ms": rt_avg_ms,
            "rt_p95_ms": rt_p95_ms,
            "rt_p99_ms": rt_p99_ms,
            "top_paths": [[path, count] for path, count in top_paths]
        }
        print(json.dumps(result, indent=2))
    else:
        avg_rt = f"{rt_avg_ms:.2f}" if rt_avg_ms is not None else "n/a"
        p95 = f"{rt_p95_ms:.2f}" if rt_p95_ms is not None else "n/a"
        p99 = f"{rt_p99_ms:.2f}" if rt_p99_ms is not None else "n/a"

        print(f"Total: {total}")
        print("By status:")
        for status in sorted(status_count_dict.keys()):
            print(f"  {status}: {status_count_dict[status]}")

        print(f"Avg RT (ms): {avg_rt}")
        print(f"P95 RT (ms): {p95}")
        print(f"P99 RT (ms): {p99}")
        print("Top paths:")
        for path, count in top_paths:
            print(f"      {count}  {path}")
    return 0


def cmd_filter(args: argparse.Namespace) -> int:
    try:
        entries = read_logs_file(args.path)
    except FileNotFoundError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

    try:
        filtered_entries = [entry.to_string() + "\n" for entry in
                            filter_options(entries, args.since, args.until, args.status, args.grep)]
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        sys.exit(1)

    if args.out is not None:
        with open(args.out, 'w') as file:
            file.writelines(filtered_entries)
    else:
        for entry in filtered_entries:
            print(entry)
    return 0


def cmd_hist(args: argparse.Namespace) -> int:
    try:
        entries = read_logs_file(args.path)
    except FileNotFoundError as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

    try:
        filtered_entries = filter_options(entries, args.since, args.until, args.status, args.grep)
    except ValueError as err:
        print(f"Error: {err}", file=sys.stderr)
        sys.exit(1)

    rt_exists = [entry for entry in filtered_entries if entry.request_time_s is not None]
    if args.strict and not rt_exists:
        print("All logs do not have request time")
        return 3

    histogram: DefaultDict[str, int] = defaultdict(int)
    bs = args.bucket_ms
    for entry in rt_exists:
        if entry.request_time_s is not None:
            rt = entry.request_time_s * 1000
            start = int(rt // bs * bs)
            end = start + bs
            time = f"{start}-{end}"
            histogram[time] += 1

    if args.json:
        print(json.dumps(histogram, indent=2))
    else:
        sorted_buckets = sorted(histogram.items(), key=lambda x: int(x[0].split('-')[0]))
        for time, count in sorted_buckets:
            h = '#' * count
            print(f"{time:>12}: {h} {count}")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="logscoper",
        description="Simple access log analyzer",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # stats
    ps = sub.add_parser("stats", help="Show aggregated stats")
    ps.add_argument("--path", required=True)
    ps.add_argument("--top", type=int, default=10)
    ps.add_argument("--since")
    ps.add_argument("--until")
    ps.add_argument("--status")
    ps.add_argument("--grep")
    ps.add_argument("--json", action="store_true")
    ps.set_defaults(func=cmd_stats)

    # filter
    pf = sub.add_parser("filter", help="Filter and print normalized lines")
    pf.add_argument("--path", required=True)
    pf.add_argument("--since")
    pf.add_argument("--until")
    pf.add_argument("--status")
    pf.add_argument("--grep")
    pf.add_argument("--out")
    pf.set_defaults(func=cmd_filter)

    # hist
    ph = sub.add_parser("hist", help="Request time histogram")
    ph.add_argument("--path", required=True)
    ph.add_argument("--bucket-ms", type=int, default=100, dest="bucket_ms")
    ph.add_argument("--since")
    ph.add_argument("--until")
    ph.add_argument("--status")
    ph.add_argument("--grep")
    ph.add_argument("--json", action="store_true")
    ph.add_argument("--strict", action="store_true")
    ph.set_defaults(func=cmd_hist)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    result = args.func(args)
    return result
