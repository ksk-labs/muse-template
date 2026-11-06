#!/usr/bin/env python3
"""行数チェック（scripts/check_line_counts.py）の恒常テスト。

評価関数 ci-line-counts の故障ケースを、実物のスクリプトを合成ツリーで
実行して測る。ケースの宣言は muse-workspace の
data/evaluator-faults/ci-line-counts.json が正であり、本テストの
ケース構成と一致させること（故障ケース側は各ケースに使うベースラインを
明示する。理由: ハーネスの埋め込み既定ベースラインは旧形式のため）。

ベースラインはテスト用の小さい数値（目安コード10・文書8、上限コード20・
文書15）を使う。例外登録は docs/handbook.md に個別上限40。

使い方: python3 scripts/test_line_counts.py
終了コード: 0 = 全ケース期待どおり。1 = 不一致あり。
標準ライブラリのみ・システム Python で動かす。
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_line_counts.py"

BASELINE = {
    "version": 2,
    "soft_target": {"code": 10, "docs": 8},
    "hard_cap": {"code": 20, "docs": 15},
    "over_cap": {
        "src/legacy.py": {
            "lines": 30,
            "reason": "上限超の既存ファイルとして登録する（テスト用の理由）",
            "source": "テスト用の固定値",
            "recorded_on": "2026-11-03",
        },
    },
    "exceptions": {
        "docs/handbook.md": {
            "max_lines": 40,
            "reason": "一つの文書に収める凝集が正当なため（テスト用の理由）",
            "source": "テスト用の固定値",
            "recorded_on": "2026-11-03",
        },
    },
    "excluded": ["docs/generated-view.md"],
}

GROWN_BASELINE = copy.deepcopy(BASELINE)
GROWN_BASELINE["over_cap"]["src/legacy.py"]["lines"] = 35

NO_REASON_BASELINE = copy.deepcopy(BASELINE)
NO_REASON_BASELINE["over_cap"]["src/legacy.py"]["reason"] = ""

NO_SOURCE_BASELINE = copy.deepcopy(BASELINE)
NO_SOURCE_BASELINE["exceptions"]["docs/handbook.md"]["source"] = ""

LEGACY_BASELINE = {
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


def run_case(files, baseline=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel, lines in files.items():
            make_file(root, rel, lines)
        baseline_path = root / "baseline.json"
        baseline_path.write_text(
            json.dumps(BASELINE if baseline is None else baseline), encoding="utf-8")
        out = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root),
             "--baseline", str(baseline_path)],
            capture_output=True, text=True)
        return out.returncode, out.stdout


CASES = [
    ("under-cap-passes", {"src/app.py": 5}, None, 0),
    ("soft-target-warns-but-passes", {"src/app.py": 15}, None, 0),
    ("new-file-over-hard-cap-fails", {"src/app.py": 21}, None, 1),
    ("doc-over-hard-cap-fails", {"docs/note.md": 16}, None, 1),
    ("ratchet-at-recorded-value-passes", {"src/legacy.py": 30}, None, 0),
    ("ratchet-grown-by-one-fails", {"src/legacy.py": 31}, None, 1),
    ("ratchet-shrunk-passes", {"src/legacy.py": 25}, None, 0),
    ("excluded-over-cap-passes", {"docs/generated-view.md": 100}, None, 0),
    ("data-file-not-targeted", {"data/ledger.json": 500}, None, 0),
    ("exception-within-max-passes", {"docs/handbook.md": 35}, None, 0),
    ("exception-over-max-fails", {"docs/handbook.md": 41}, None, 1),
    ("exception-no-longer-needed-passes", {"docs/handbook.md": 10}, None, 0),
    ("ratchet-intentional-growth-passes", {"src/legacy.py": 35}, GROWN_BASELINE, 0),
    ("over-cap-entry-without-reason-errors", {"src/legacy.py": 30}, NO_REASON_BASELINE, 2),
    ("exception-without-source-errors", {"docs/handbook.md": 35}, NO_SOURCE_BASELINE, 2),
    ("legacy-v1-at-value-passes", {"src/legacy.py": 30}, LEGACY_BASELINE, 0),
    ("legacy-v1-grown-fails", {"src/legacy.py": 31}, LEGACY_BASELINE, 1),
]


def main():
    failures = []
    for case_id, files, baseline, expect in CASES:
        code, stdout = run_case(files, baseline)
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


def test_line_counts():
    """pytest から 17 ケース＋欠損ベースラインの計 18 ケースを実行する。

    CI の environment ジョブは test_*.py があると pytest を走らせる。
    このファイルが pytest で収集するテストを1件も持たないと pytest は
    終了コード 5（no tests ran）で失敗するため、pytest 用の入口を置く。
    直接実行（python3 scripts/test_line_counts.py）も従来どおり使える。
    雛形 HEAD の同ファイルにはこの関数は無く、本リポジトリへの伝播時の
    追加である（雛形側へも同じ追加を提案する。AQ-034 の実行記録を参照）。
    """
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
