#!/usr/bin/env python3
"""差分連動の文書更新チェック（仕組みの変更に文書の同伴を求める機械検査）。

背景: 規約（muse-workspace README「プロジェクト記録と仕組み化」、
~/AGENTS.md の D01）は「仕組みを変えたら、それを説明する文書を
同じ変更で更新する」と定めるが、従来は文章の規則（層 (4)〜(3)）で
しかなかった。本チェックは差分そのものから決定的に判定する:
指定した範囲の変更ファイルに機構ファイルが含まれていながら、
文書ファイルが1件も含まれていない変更を失敗とする。

機構ファイル（この範囲が本チェックの対象範囲であり、正はこの列挙）:
  - .github/ 配下すべて（ワークフロー、actionlint 設定、Dependabot 設定）
  - scripts/hooks/ 配下（git フック）
  - scripts/*.sh（検査・生成・設置のシェル機構）
  - scripts/check_*.py と scripts/generate_*.py（検査と生成器）
  - scripts/line-count-baseline.json（行数チェックのしきい値そのもの）
  - .pyre_configuration と .pysa-models/ 配下（taint 解析の設定）
文書ファイル: 拡張子 .md のファイルすべて（README、docs/、CHANGELOG、
AGENTS.md 等）。生成物 docs/feature-map.md も文書として数える
（機構の変更で地図が動く場合の同伴先になるため）。

対象外として記録する範囲: テストファイル（scripts/test_*.py）のみの
変更は機構の振る舞いを変えないため対象にしない。機構ファイルの
列挙に無い種別（例: 将来追加される別形式のガード）が現れたら、
この列挙自体を更新する変更として扱う。

使い方:
  python3 scripts/check_doc_accompaniment.py [範囲]
  範囲は git diff の範囲表記（例: origin/main..HEAD）。省略時は
  HEAD のツリー全体を機構ファイルの有無だけで判定するのではなく、
  対象外として終了コード 0 で終わる（差分が無い単独実行は判定材料が
  無いため。CI は必ず範囲を渡す）。範囲が明示されたのに使えない
  場合は終了コード 2 で終わる（黙って合格させない）。git リポジトリの
  中で実行していない場合は、範囲の有無によらず終了コード 2 とする
  （実行場所自体が判定不能なため）。

終了コード: 0 = 違反なし（対象外を含む）, 1 = 機構のみの変更,
2 = 実行エラー（範囲が使えない、git リポジトリでない等）
標準ライブラリのみ・システム Python で動かす。
"""
import re
import subprocess
import sys
from pathlib import Path

MECHANISM_PATTERNS = [
    re.compile(r"^\.github/"),
    re.compile(r"^scripts/hooks/"),
    re.compile(r"^scripts/[^/]+\.sh$"),
    re.compile(r"^scripts/check_[^/]+\.py$"),
    re.compile(r"^scripts/generate_[^/]+\.py$"),
    re.compile(r"^scripts/line-count-baseline\.json$"),
    re.compile(r"^\.pyre_configuration$"),
    re.compile(r"^\.pysa-models/"),
]


def is_mechanism(path):
    return any(p.search(path) for p in MECHANISM_PATTERNS)


def is_document(path):
    return path.endswith(".md")


def judge(changed_files):
    """(exit_code, message) for a list of changed paths."""
    mechanism = [p for p in changed_files if is_mechanism(p)]
    documents = [p for p in changed_files if is_document(p)]
    if mechanism and not documents:
        return 1, (
            "機構ファイルの変更に文書ファイルの変更が同伴していません。"
            f"機構: {', '.join(mechanism)}。"
            "仕組みを説明する文書（README、docs/、AGENTS.md 等）を"
            "同じ変更で更新してください。")
    if mechanism:
        return 0, f"機構の変更に文書が同伴しています（機構 {len(mechanism)} 件、文書 {len(documents)} 件）"
    return 0, "機構ファイルの変更はありません"


def changed_files_for_range(range_spec, root):
    result = subprocess.run(
        ["git", "diff", "--name-only", range_spec],
        cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        return None
    return [line for line in result.stdout.splitlines() if line.strip()]


def main(argv):
    range_spec = argv[1] if len(argv) > 1 else ""
    probe = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True, text=True)
    if probe.returncode != 0:
        print("check_doc_accompaniment: git リポジトリの中で実行してください",
              file=sys.stderr)
        return 2
    root = Path(probe.stdout.strip())
    if not range_spec:
        print("check_doc_accompaniment: 範囲が指定されていないため対象外です"
              "（CI は差分範囲を渡します）")
        return 0
    files = changed_files_for_range(range_spec, root)
    if files is None:
        print(f"check_doc_accompaniment: 指定された範囲が使えません: {range_spec}",
              file=sys.stderr)
        return 2
    code, message = judge(files)
    print(f"check_doc_accompaniment: {message}", file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
