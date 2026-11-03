#!/usr/bin/env python3
"""行数チェック（scripts/check_line_counts.py）の恒常テスト。

評価関数 ci-line-counts の故障ケースを、実物のスクリプトを合成ツリーで
実行して測る。ケースの宣言は muse-workspace の
data/evaluator-faults/ci-line-counts.json が正であり、本テストの
ケース構成と一致させること。

使い方: python3 scripts/test_line_counts.py
終了コード: 0 = 全ケース期待どおり。1 = 不一致あり。
標準ライブラリのみ・システム Python で動かす。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_line_counts.py"

BASELINE = {
    "version": 1,
    "soft_target": {"code": 10, "docs": 8},
    "hard_cap": {"code": 20, "docs": 15},
    "over_cap": {"src/legacy.py": 30},
    "excluded": ["docs/generated-view.md"],
}


def make_file(root, rel, lines):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"line {i}\n" for i in range(lines)), encoding="utf-8")


def run_case(files):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel, lines in files.items():
            make_file(root, rel, lines)
        baseline = root / "baseline.json"
        baseline.write_text(json.dumps(BASELINE), encoding="utf-8")
        out = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root),
             "--baseline", str(baseline)],
            capture_output=True, text=True)
        return out.returncode, out.stdout


CASES = [
    ("under-cap-passes", {"src/app.py": 5}, 0),
    ("soft-target-warns-but-passes", {"src/app.py": 15}, 0),
    ("new-file-over-hard-cap-fails", {"src/app.py": 21}, 1),
    ("doc-over-hard-cap-fails", {"docs/note.md": 16}, 1),
    ("ratchet-at-recorded-value-passes", {"src/legacy.py": 30}, 0),
    ("ratchet-grown-by-one-fails", {"src/legacy.py": 31}, 1),
    ("ratchet-shrunk-passes", {"src/legacy.py": 25}, 0),
    ("excluded-over-cap-passes", {"docs/generated-view.md": 100}, 0),
    ("data-file-not-targeted", {"data/ledger.json": 500}, 0),
]


def main():
    failures = []
    for case_id, files, expect in CASES:
        code, stdout = run_case(files)
        ok = code == expect
        print(f"{'OK ' if ok else 'NG '} {case_id}: 終了コード {code}（期待 {expect}）")
        if not ok:
            failures.append((case_id, code, expect, stdout))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        out = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root),
             "--baseline", str(root / "missing.json")],
            capture_output=True, text=True)
        ok = out.returncode == 2
        print(f"{'OK ' if ok else 'NG '} missing-baseline-errors: 終了コード {out.returncode}（期待 2）")
        if not ok:
            failures.append(("missing-baseline-errors", out.returncode, 2, out.stdout))
    total = len(CASES) + 1
    if failures:
        print(f"行数チェックのテスト: {total - len(failures)}/{total} 通過")
        return 1
    print(f"行数チェックのテスト: {total}/{total} 通過")
    return 0


if __name__ == "__main__":
    sys.exit(main())
