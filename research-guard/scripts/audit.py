"""ResearchGuard: read local counts or a tool event export. Python 3.9+."""
import argparse
import io
import json
import re
import sys
from contextlib import ExitStack
from pathlib import Path


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 有重复字段")
        obj[key] = value
    return obj


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def audit_counts(obj):
    if not isinstance(obj, dict) or set(obj) != {"groups"}:
        raise ValueError("需要含 groups 数组的对象")
    groups = obj["groups"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups 不能为空")
    names, rows = set(), []
    for i, row in enumerate(groups, 1):
        if not isinstance(row, dict) or set(row) != {"name", "total", "hits", "failures"}:
            raise ValueError(f"第 {i} 组需要 name、total、hits、failures")
        name = row["name"]
        if (not isinstance(name, str) or not name.strip() or name.strip() in names
                or len(name) > 120 or not name.isprintable()):
            raise ValueError(f"第 {i} 组名称无效或重复")
        names.add(name.strip())
        total, hits, bad = (row[k] for k in ("total", "hits", "failures"))
        if any(type(v) is not int for v in (total, hits, bad)) or not 0 <= bad <= hits <= total:
            raise ValueError(f"第 {i} 组应为整数且 0 ≤ failures ≤ hits ≤ total")
        status = ("发现失败样本，须复核" if bad else "未采样" if total == 0
                  else "未命中目标" if hits == 0 else "仅在命中样本内未见失败")
        rows.append(dict(row, status=status))
    failed = sum(r["failures"] > 0 for r in rows)
    empty = sum(r["hits"] == 0 for r in rows)
    return {"groups": rows, "empty_groups": empty, "failing_groups": failed,
            "scope": "根据提交的计数核算，未验证实验执行、观测独立性或一般命题。"}, int(bool(failed or empty))


def as_dict(value):
    return value if isinstance(value, dict) else {}


def visible_marker(msg):
    # Examine only public assistant text. A mention can also be a quotation.
    parts = msg.get("content", [])
    if isinstance(parts, str):
        parts = [{"type": "text", "text": parts}]
    if not isinstance(parts, list):
        return False
    return any(isinstance(p, dict) and p.get("type") in ("text", "output_text")
               and isinstance(p.get("text"), str) and re.search(r"\[Called tool\b", p["text"], re.I)
               for p in parts)


def event(obj):
    kind = obj.get("type")
    d = as_dict(obj.get("data"))
    p = as_dict(obj.get("payload"))
    item = as_dict(obj.get("item"))
    if kind == "assistant/message" and visible_marker(as_dict(d.get("message"))):
        return "marker", "", None
    if kind in ("tool/call", "tool/result"):
        m = as_dict(d.get("message"))
        ident = d.get("callId") or m.get("toolCallId")
        key = ("dsh", d.get("turn"), ident)
        if kind == "tool/call":
            return "start", key, None
        failed = any(r.get("isError") is True or r.get("error") or
                     r.get("status") in ("failed", "error", "cancelled", "canceled")
                     for r in (m, d))
        code = d.get("exitCode", m.get("exitCode"))
        return "end", key, "failed" if failed or (type(code) is int and code != 0) else "receipt"
    if kind == "response_item":
        t = p.get("type")
        if t == "message" and p.get("role") == "assistant" and visible_marker(p):
            return "marker", "", None
        if t in ("function_call", "custom_tool_call", "function_call_output", "custom_tool_call_output"):
            mode = "end" if t.endswith("_output") else "start"
            return mode, ("response", None, p.get("call_id")), "receipt"
    if kind == "item.completed" and item.get("type") == "agent_message":
        if visible_marker({"content": item.get("text")}):
            return "marker", "", None
    if kind in ("item.started", "item.completed") and item.get("type") == "command_execution":
        key = ("exec", None, item.get("id"))
        if kind == "item.started":
            return "start", key, None
        code, status = item.get("exit_code"), item.get("status")
        if status in ("failed", "error", "cancelled", "canceled", "declined") or (type(code) is int and code):
            outcome = "failed"
        elif status == "completed" and type(code) is int and code == 0:
            outcome = "exit_zero"
        else:
            outcome = "receipt"
        return "end", key, outcome
    return None


def audit_events(lines):
    labels = ("exit_zero", "receipt", "failed", "unmatched_call", "unmatched_result",
              "marker", "invalid", "duplicate")
    counts = dict.fromkeys(labels, 0)
    positions = {k: [] for k in labels}
    active, seen = {}, set()
    ignored = 0

    def add(tag, line):
        counts[tag] += 1
        if len(positions[tag]) < 10:
            positions[tag].append(line)

    for line, raw in enumerate(lines, 1):
        if not raw.strip():
            continue
        try:
            obj = decode(raw)
            if not isinstance(obj, dict):
                raise ValueError()
            record = event(obj)
        except (ValueError, TypeError, RecursionError):
            add("invalid", line)
            continue
        if record is None:
            ignored += 1
            continue
        mode, key, state = record
        if mode == "marker":
            add(mode, line)
            continue
        if (not isinstance(key[-1], str) or not key[-1].strip()
                or not isinstance(key[1], (int, str, type(None)))):
            add("invalid", line)
            continue
        if mode == "start":
            if key in seen:
                add("duplicate", line)
                active.pop(key, None)
            else:
                seen.add(key)
                active[key] = line
        elif key not in active:
            add("unmatched_result", line)
        else:
            add(state, [active.pop(key), line])
    for number in active.values():
        add("unmatched_call", number)
    matched = sum(counts[k] for k in ("receipt", "failed", "exit_zero"))
    flagged = any(counts[k] for k in labels[2:]) or matched == 0
    return {"counts": counts, "lines": {k: v for k, v in positions.items() if v},
            "ignored": ignored, "matched": matched,
            "scope": "只核对事件结构。回执不保证成功，退出码为零也不证明输出正确。"}, int(flagged)


def explain(data):
    if "groups" in data:
        for row in data["groups"]:
            print(f"{row['name']}  命中 {row['hits']}/{row['total']}  失败 {row['failures']}  {row['status']}")
        print(f"未覆盖 {data['empty_groups']} 组，有失败样本 {data['failing_groups']} 组。")
    else:
        titles = {"exit_zero": "命令退出码为零", "receipt": "仅确认收到回执", "failed": "回执显示失败",
                  "unmatched_call": "调用缺回执", "unmatched_result": "回执缺调用",
                  "marker": "回复中有调用样式文字，可能是引用", "invalid": "格式异常",
                  "duplicate": "调用编号重复"}
        print(f"已配对 {data['matched']} 次，其他未识别或无关事件 {data['ignored']} 条。")
        for tag, loc in data["lines"].items():
            print(f"{titles[tag]}  {data['counts'][tag]} 项  行号示例 {loc}")
        if not data["matched"]:
            print("没有可配对的证据。请检查格式、截取范围和事件编号。")
    print(data["scope"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", nargs="?", choices=("counts", "events"))
    ap.add_argument("file", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        if args.mode or args.file:
            ap.error("--demo 不能同时指定其他输入")
        args.mode = "counts"
        args.file = str(Path(__file__).resolve().parents[1] / "references" / "example-counts.json")
    if not args.mode or not args.file:
        ap.error("请指定 counts 或 events 和输入文件，也可用 --demo")
    try:
        with ExitStack() as stack:
            if args.file == "-":
                stream = sys.stdin
            else:
                path = Path(args.file)
                if not path.is_file():
                    raise ValueError("输入须是存在的本地文件")
                raw = stack.enter_context(path.open("rb"))
                if path.suffix.lower() in (".zst", ".zstd"):
                    try:
                        import zstandard
                    except ImportError:
                        raise ValueError("当前环境缺少可选 zstandard，请改用已解压的 JSONL")
                    raw = stack.enter_context(zstandard.ZstdDecompressor().stream_reader(raw, read_across_frames=True))
                stream = stack.enter_context(io.TextIOWrapper(raw, encoding="utf-8-sig"))
            if args.mode == "counts":
                data, status = audit_counts(decode(stream.read()))
            else:
                data, status = audit_events(stream)
    except Exception as exc:
        message = str(exc) if isinstance(exc, ValueError) and not isinstance(exc, UnicodeError) else type(exc).__name__
        print(json.dumps({"error": message}, ensure_ascii=False), file=sys.stderr)
        return 2
    if args.demo:
        data["scope"] = "演示数据。" + data["scope"]
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        explain(data)
    return status


if __name__ == "__main__":
    sys.exit(main())
