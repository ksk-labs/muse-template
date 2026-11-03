#!/usr/bin/env python3
"""ファイル行数の決定的チェック（読み手負荷の規約の機械検査）。

背景: 手書きファイルは作成時点では行数を守っても、修正の繰り返しで
際限なく伸び、人間にも AI にも読めなくなる。本チェックは次の層で
それを止める。

1. 目安（soft_target）: 超えたら警告を出す（失敗にはしない）。
   分割の検討を始める水準。
2. 上限（hard_cap）: ベースラインに登録の無いファイルが超えたら失敗。
3. ラチェット（over_cap）: 上限を既に超えている既存ファイルは、
   ベースラインに現状の行数を理由・出所つきで記録し、その値を
   超えたら失敗する。減らす方向は常に可。登録値を増やすこと自体は
   意図的な変更として認めるが、その場合は行数と併せて理由・出所を
   付け替える変更として行う（理由・出所の無い登録や付け替えの無い
   増加は成立しない。下記のベースライン検証を参照）。
4. 例外（exceptions）: 一つのファイルに収める凝集が正当なファイルは、
   ベースラインへ理由・出所つきで個別上限（max_lines）を登録できる。
   個別上限を超えたら失敗する。上限以下に戻ったファイルは、例外・
   ラチェットとも登録の解除を警告で促す。

対象はコードと手書き文書のみ。データ実体（JSON 等）と生成物は
対象にしない（生成物はベースラインの excluded に明示する）。
数値の根拠と出所、業界標準の調査は muse-workspace のプロジェクト
記録と docs/2026-11-03-line-count-standards-research.md に記録する。

ベースラインの形式（version 2）:
  {
    "version": 2,
    "soft_target": {"code": 300, "docs": 300},
    "hard_cap": {"code": 600, "docs": 600},
    "over_cap": {"パス": {"lines": 行数, "reason": "理由",
                          "source": "出所", "recorded_on": "YYYY-MM-DD"}},
    "exceptions": {"パス": {"max_lines": 行数, "reason": "理由",
                            "source": "出所", "recorded_on": "YYYY-MM-DD"}},
    "excluded": ["生成ビュー等のパス"]
  }
  version 1（旧形式）は over_cap の値が行数の整数で、理由・出所が
  記録されていない。移行期間のみ受理し、実行のたびに移行を促す
  警告を出す。exceptions は version 2 でのみ有効。

使い方:
  python3 scripts/check_line_counts.py                  検査する
  python3 scripts/check_line_counts.py --write-baseline ベースラインを現状で再生成する
    再生成では over_cap を現状の行数で作り直す。行数が変わらない登録は
    理由・出所を引き継ぎ、行数が増えた登録と新規登録は理由・出所が
    空になる（記入するまでチェックはエラーになるため、無言の引き上げは
    機械的に成立しない）。exceptions は意図的な登録なので書き換えない。

終了コード: 0 = 合格（警告はありうる）。1 = 違反あり。
2 = ベースラインが読めない・形式が不正等、検査できない状態
（黙って通さない）。
標準ライブラリのみ・システム Python で動かす。
"""
import datetime
import json
import re
import sys
from pathlib import Path

CODE_EXTS = {".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".sh", ".go", ".rs", ".pysa", ".tla", ".mmd"}
DOC_EXTS = {".md"}
EXCLUDED_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".scratch"}
DEFAULT_BASELINE = Path(__file__).resolve().parent / "line-count-baseline.json"
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def classify(path):
    ext = path.suffix.lower()
    if ext in CODE_EXTS:
        return "code"
    if ext in DOC_EXTS:
        return "docs"
    return None


def count_lines(path):
    text = path.read_text(encoding="utf-8")
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def iter_targets(root, excluded):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if any(part in EXCLUDED_DIRS for part in Path(rel).parts):
            continue
        if rel in excluded:
            continue
        if classify(path) is None:
            continue
        yield rel, path


def _is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _validate_entry(path, entry, lines_key):
    if not isinstance(entry, dict):
        raise ValueError(f"ベースラインの登録 {path} はオブジェクト形式でなければなりません（version 2）")
    if not _is_positive_int(entry.get(lines_key)):
        raise ValueError(f"ベースラインの登録 {path} の {lines_key} は正の整数でなければなりません")
    for field in ("reason", "source"):
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            raise ValueError(
                f"ベースラインの登録 {path} に {field}（理由・出所）がありません。"
                "行数の登録は理由と出所を記録した意図的な変更として行ってください")
    recorded = entry.get("recorded_on")
    if not isinstance(recorded, str) or not DATE_RE.match(recorded):
        raise ValueError(f"ベースラインの登録 {path} の recorded_on は YYYY-MM-DD 形式でなければなりません")
    try:
        datetime.date.fromisoformat(recorded)
    except ValueError:
        raise ValueError(f"ベースラインの登録 {path} の recorded_on が実在する日付ではありません: {recorded}")


def load_baseline(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("soft_target", "hard_cap", "over_cap", "excluded"):
        if key not in data:
            raise ValueError(f"ベースラインに必須キー {key} がありません")
    version = data.get("version", 1)
    if version not in (1, 2):
        raise ValueError(f"ベースラインの version が不正です: {version}")
    for kind in ("code", "docs"):
        if not _is_positive_int(data["soft_target"].get(kind)):
            raise ValueError(f"ベースラインの soft_target.{kind} は正の整数でなければなりません")
        if not _is_positive_int(data["hard_cap"].get(kind)):
            raise ValueError(f"ベースラインの hard_cap.{kind} は正の整数でなければなりません")
    if not isinstance(data["excluded"], list) or not all(isinstance(p, str) for p in data["excluded"]):
        raise ValueError("ベースラインの excluded はパスのリストでなければなりません")
    data.setdefault("exceptions", {})
    if version == 1:
        for rel, value in data["over_cap"].items():
            if not _is_positive_int(value):
                raise ValueError(f"ベースラインの登録 {rel} の行数は正の整数でなければなりません")
        return data
    excluded = set(data["excluded"])
    for rel, entry in data["over_cap"].items():
        _validate_entry(rel, entry, "lines")
        if classify(Path(rel)) is None:
            raise ValueError(f"ベースラインの登録 {rel} は行数チェックの対象外のファイルです")
        if rel in excluded:
            raise ValueError(f"ベースラインの登録 {rel} が excluded と重複しています")
    for rel, entry in data["exceptions"].items():
        _validate_entry(rel, entry, "max_lines")
        kind = classify(Path(rel))
        if kind is None:
            raise ValueError(f"ベースラインの例外登録 {rel} は行数チェックの対象外のファイルです")
        if rel in excluded:
            raise ValueError(f"ベースラインの例外登録 {rel} が excluded と重複しています")
        if rel in data["over_cap"]:
            raise ValueError(f"ベースラインの登録 {rel} が over_cap と exceptions の両方にあります")
        if entry["max_lines"] <= data["hard_cap"][kind]:
            raise ValueError(
                f"ベースラインの例外登録 {rel} の max_lines は上限 {data['hard_cap'][kind]} 行より"
                "大きくなければ登録する意味がありません")
    return data


def _recorded_lines(entry):
    return entry["lines"] if isinstance(entry, dict) else entry


def check(root, baseline):
    excluded = set(baseline["excluded"])
    over_cap = baseline["over_cap"]
    exceptions = baseline.get("exceptions", {}) if baseline.get("version") == 2 else {}
    warnings = []
    violations = []
    seen = set()
    for rel, path in iter_targets(root, excluded):
        kind = classify(path)
        seen.add(rel)
        try:
            lines = count_lines(path)
        except (UnicodeDecodeError, OSError) as exc:
            violations.append(f"{rel}: 行数を数えられません（{exc}）")
            continue
        hard = baseline["hard_cap"][kind]
        if rel in over_cap:
            recorded = _recorded_lines(over_cap[rel])
            if lines > recorded:
                if baseline.get("version") == 2:
                    hint = ("登録値を増やす場合は、行数と併せて理由・出所を付け替える変更として"
                            "行ってください（理由・出所の無い登録はエラーになります）")
                else:
                    hint = ("意図的な増加は、ベースラインを version 2 へ移行し理由・出所つきで"
                            "登録値を更新する変更として行ってください")
                violations.append(f"{rel}: {lines} 行。ラチェット記録値 {recorded} 行を超えました（{hint}）")
            elif lines <= hard:
                warnings.append(f"{rel}: {lines} 行。上限 {hard} 行以下に戻りました（ラチェット登録の解除を検討）")
            continue
        if rel in exceptions:
            max_lines = exceptions[rel]["max_lines"]
            if lines > max_lines:
                violations.append(
                    f"{rel}: {lines} 行。例外登録の個別上限 {max_lines} 行を超えました"
                    "（分割するか、個別上限の変更と理由・出所の付け替えを伴う例外登録の更新を行ってください）")
            elif lines <= hard:
                warnings.append(f"{rel}: {lines} 行。上限 {hard} 行以下に戻りました（例外登録の解除を検討）")
            continue
        soft = baseline["soft_target"][kind]
        if lines > hard:
            violations.append(
                f"{rel}: {lines} 行。上限 {hard} 行（{kind}）を超えました"
                "（分割するか、一つのファイルに収める凝集が正当な場合は、ベースラインの exceptions へ"
                "理由・出所つきで個別上限を登録してください）")
        elif lines > soft:
            warnings.append(f"{rel}: {lines} 行。目安 {soft} 行（{kind}）を超えています（分割を検討）")
    for rel in sorted(set(over_cap) | set(exceptions)):
        if rel not in seen:
            warnings.append(f"{rel}: ベースラインに登録されていますがファイルが存在しません（登録の解除を検討）")
    return warnings, violations


def write_baseline(root, baseline_path):
    existing = {}
    if baseline_path.exists():
        existing = load_baseline(baseline_path)
    today = datetime.date.today().isoformat()
    old_over_cap = existing.get("over_cap", {})
    exceptions = existing.get("exceptions", {}) if existing.get("version") == 2 else {}
    baseline = {
        "version": 2,
        "soft_target": existing.get("soft_target", {"code": 300, "docs": 300}),
        "hard_cap": existing.get("hard_cap", {"code": 600, "docs": 600}),
        "over_cap": {},
        "exceptions": dict(sorted(exceptions.items())),
        "excluded": existing.get("excluded", []),
    }
    excluded = set(baseline["excluded"])
    needs_reason = []
    for rel, path in iter_targets(root, excluded):
        if rel in exceptions:
            continue
        kind = classify(path)
        lines = count_lines(path)
        if lines <= baseline["hard_cap"][kind]:
            continue
        old = old_over_cap.get(rel)
        if isinstance(old, dict) and old.get("lines") == lines:
            entry = {"lines": lines, "reason": old["reason"],
                     "source": old["source"], "recorded_on": old["recorded_on"]}
        else:
            entry = {"lines": lines, "reason": "", "source": "", "recorded_on": today}
            needs_reason.append(rel)
        baseline["over_cap"][rel] = entry
    baseline["over_cap"] = dict(sorted(baseline["over_cap"].items()))
    baseline_path.write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return baseline, needs_reason


def main(argv):
    root = Path(__file__).resolve().parent.parent
    baseline_path = DEFAULT_BASELINE
    if "--root" in argv:
        root = Path(argv[argv.index("--root") + 1]).resolve()
    if "--baseline" in argv:
        baseline_path = Path(argv[argv.index("--baseline") + 1])
    if "--write-baseline" in argv:
        try:
            baseline, needs_reason = write_baseline(root, baseline_path)
        except (ValueError, json.JSONDecodeError) as exc:
            print(f"既存のベースラインを読めないため再生成できません: {exc}")
            return 2
        print(f"ベースラインを書きました: {baseline_path}"
              f"（上限超の登録 {len(baseline['over_cap'])} 件、例外登録 {len(baseline['exceptions'])} 件）")
        if needs_reason:
            print("次の登録は行数が増えたか新規のため、理由・出所が未記入です。"
                  "記入するまでチェックはエラー（終了コード2）になります: " + "、".join(needs_reason))
        return 0
    if not baseline_path.exists():
        print(f"ベースラインがありません: {baseline_path}（--write-baseline で作成してください）")
        return 2
    try:
        baseline = load_baseline(baseline_path)
    except (ValueError, json.JSONDecodeError) as exc:
        print(f"ベースラインを読めません: {exc}")
        return 2
    if baseline.get("version") == 1:
        print("警告: ベースラインは旧形式（version 1）で、ラチェット登録に理由・出所が記録されていません"
              "（version 2 へ移行してください。--write-baseline で移行できます）")
    warnings, violations = check(root, baseline)
    for w in warnings:
        print(f"警告: {w}")
    for v in violations:
        print(f"違反: {v}")
    if violations:
        print(f"行数チェック: 違反 {len(violations)} 件、警告 {len(warnings)} 件")
        return 1
    print(f"行数チェック: 合格（警告 {len(warnings)} 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
