"""Offline validator for supplied paths on a three-district grid. Python 3.9+."""
import json
import sys
from itertools import permutations
from pathlib import Path

LABELS = "ABC"


def neighbors(p):
    r, c = p
    return ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))


def board(rows):
    if not isinstance(rows, list) or not rows or len(rows) % 3:
        raise ValueError("棋盘应有 3n 行，n 为正整数")
    size = len(rows)
    regions = {k: set() for k in LABELS}
    for r, row in enumerate(rows, 1):
        if not isinstance(row, str) or len(row) != size:
            raise ValueError(f"第 {r} 行应有 {size} 格")
        for c, k in enumerate(row, 1):
            if k not in regions:
                raise ValueError(f"第 {r} 行第 {c} 列须为 A、B 或 C")
            regions[k].add((r, c))
    counts = {k: len(v) for k, v in regions.items()}
    expected = size * size // 3
    if set(counts.values()) != {expected}:
        raise ValueError(f"各区应有 {expected} 格，实测 {counts}")
    for k, region in regions.items():
        rest = region.copy()
        start = min(rest)
        rest.remove(start)
        stack = [start]
        while stack:
            for cell in neighbors(stack.pop()):
                if cell in rest:
                    rest.remove(cell)
                    stack.append(cell)
        if rest:
            raise ValueError(f"{k} 区不连通，{start} 与 {min(rest)} 之间无区内共边路径")
    w = size // 3 + 1
    table = {}
    for k, points in regions.items():
        table[k] = {
            "上": sum(r <= w for r, c in points),
            "下": sum(r > size - w for r, c in points),
            "左": sum(c <= w for r, c in points),
            "右": sum(c > size - w for r, c in points),
        }
    phi = min(min(row.values()) for row in table.values())
    clear = [k + "/" + side for k, row in table.items() for side, count in row.items() if count == 0]
    return regions, {"每区格数": expected, "Φ": phi, "避开": clear, "边带交数": table}


def distance(a, b):
    overlap = {(i, j): len(a[i] & b[j]) for i in LABELS for j in LABELS}
    return sum(map(len, a.values())) - max(
        sum(overlap[i, j] for i, j in zip(LABELS, order)) for order in permutations(LABELS)
    )


def step(a, b):
    fixed = [(i, j) for i in LABELS for j in LABELS if a[i] == b[j]]
    if len(fixed) == 3:
        raise ValueError("棋盘相同或只改了区名，属于空操作")
    if len(fixed) != 1:
        raise ValueError("没有保留完整区域，不能直接一步重划")
    old, new = fixed[0]
    u, v = (a[k] for k in LABELS if k != old)
    if not any(q in v for p in u for q in neighbors(p)):
        raise ValueError("参与合并的两个旧区不共边")
    return {"保留区": old + "→" + new, "改格数": distance(a, b)}


def audit(paths):
    if not isinstance(paths, dict) or not paths:
        raise ValueError("需要非空的路径名到棋盘序列的映射")
    reports = {}
    first = last = None
    same_start = same_end = True
    for name, seq in paths.items():
        pos = "输入"
        try:
            if not isinstance(seq, list) or not seq:
                raise ValueError("每条路径至少需要一张棋盘")
            states, steps = [], []
            for idx, rows in enumerate(seq):
                pos = f"第 {idx+1} 张图"
                now, info = board(rows)
                if idx == 0:
                    start = now
                else:
                    if len(rows) != len(seq[0]):
                        raise ValueError("棋盘尺寸与起点不一致")
                    pos = f"第 {idx} 步"
                    steps.append(step(prev, now))
                prev = now
                states.append(info)
            if first is None:
                first, last = start, now
            same_start &= all(r in first.values() for r in start.values())
            same_end &= all(r in last.values() for r in now.values())
            reports[name] = {"合法": True, "各图": states, "步骤": steps,
                             "累计格次": sum(s["改格数"] for s in steps),
                             "首尾距离": distance(start, now), "终点达标": info["Φ"] == 0}
        except ValueError as error:
            reports[name] = {"合法": False, "位置": pos, "原因": str(error)}
    ok = all(x["合法"] for x in reports.values())
    result = {"全部合法": ok, "路径": reports}
    if ok and len(paths) > 1:
        result.update({"起点相同": same_start, "终点相同": same_end})
    return result


def main(arg):
    if arg == "--demo":
        arg = Path(__file__).resolve().parents[1] / "references" / "example.json"
    raw = sys.stdin.read() if arg == "-" else Path(arg).read_text(encoding="utf-8-sig")
    result = audit(json.loads(raw))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["全部合法"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("用法: check.py <路径.json | - | --demo>")
    try:
        sys.exit(main(sys.argv[1]))
    except (ValueError, OSError) as exc:
        print(json.dumps({"输入错误": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
