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

雛形伝播の免除（2026-11-30、ユーザーの決定）:
  雛形（muse-template）からの同期（伝播）は、機構の文書が雛形側に
  あるため、同期先で文書を変更する必要がない。次の2条件をともに
  満たす変更は、文書の同伴が無くても合格とする。
  (1) 雛形伝播の PR であること。ワークフローが環境変数
      TEMPLATE_SYNC=true を立てる（PR の head ブランチが
      chore/template-propagation- で始まる場合に限る）。
  (2) 変更ファイルがすべて雛形管理ファイルであること。下の
      TEMPLATE_MANAGED_PATTERNS に一致し、かつ
      scripts/line-count-baseline.json（各リポジトリ固有のデータ）
      を含まないこと。
  scripts/ の範囲は、監査（audit-repos.py の audit-canonical-files）
  の動的な導出（雛形 main の scripts/ 配下）と一致する。雛形管理
  ファイルが将来増えた場合は、この一覧を文書つきで拡張する（増えた
  ファイルの伝播は一覧が追いつくまで失敗して表面化する。黙って
  通さない安全側の振る舞いである）。

版数だけの差分の免除（2026-12-05、ユーザーの承認）:
  GitHub Actions の版数上げ（Dependabot の版上げ PR 等）は、変更行が
  すべて `uses: <owner>/<action>@<SHA> # v<semver>` の形の行だけから
  なる差分であり、文書で説明すべき実質を持たない。テストファイル
  だけの変更を対象外とするのと同じ理由で、次の2条件をともに満たす
  変更は、文書の同伴が無くても合格とする。判定は変更の作成者では
  なく差分の内容で行う。
  (1) 機構ファイルの変更があり、文書ファイルの変更が無いこと。
  (2) 差分の追加・削除行がすべて版数行の形に一致すること。1行でも
      他の変更が混じれば免除しない。
  この免除は機構の実質変更には適用されない（版数行以外の行が混じる
  ため、条件 (2) で必ず落ちる）。差分そのものが取得できない場合は
  免除しない（安全側）。

使い方:
  python3 scripts/check_doc_accompaniment.py [範囲]
  範囲は git diff の範囲表記（例: origin/main..HEAD）。省略時は
  HEAD のツリー全体を機構ファイルの有無だけで判定するのではなく、
  対象外として終了コード 0 で終わる（差分が無い単独実行は判定材料が
  無いため。CI は必ず範囲を渡す）。範囲が明示されたのに使えない
  場合は終了コード 2 で終わる（黙って合格させない）。git リポジトリの
  中で実行していない場合は、範囲の有無によらず終了コード 2 とする
  （実行場所自体が判定不能なため）。
  雛形伝播の場合は環境変数 TEMPLATE_SYNC=true を立てる。

終了コード: 0 = 違反なし（対象外・雛形伝播の免除を含む）, 1 = 機構のみの変更,
2 = 実行エラー（範囲が使えない、git リポジトリでない等）
標準ライブラリのみ・システム Python で動かす。
"""
import os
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

# 雛形管理ファイル（雛形伝播で同期されるファイル）。scripts/ の範囲は
# 監査の audit-canonical-files の動的な導出と同じ。非 scripts/ は
# 伝播の実績（2026-11-02 バッチ5、2026-11-30 の伝播）で確認したもの
# だけを列挙する。actionlint.yaml は伝播の実績が未確認のため含めない。
TEMPLATE_MANAGED_PATTERNS = [
    re.compile(r"^scripts/"),
    re.compile(r"^\.github/workflows/checks\.yml$"),
    re.compile(r"^\.github/dependabot\.yml$"),
    re.compile(r"^\.gitignore$"),
    re.compile(r"^\.pyre_configuration$"),
    re.compile(r"^\.pysa-models/"),
    re.compile(r"^docs/research-capture-template\.md$"),
]

# 雛形管理ファイルから除くもの（各リポジトリ固有のデータ）。
# 監査の CANONICAL_EXCLUDED_PATHS と同じ理由。
TEMPLATE_MANAGED_EXCLUDED = re.compile(r"^scripts/line-count-baseline\.json$")

# 版数行の形: uses: <owner>/<action>@<SHA 40桁16進> # v<semver>。
# 先頭の "- " は YAML のステップ列挙の形を許すためのもの。
VERSION_LINE = re.compile(
    r"^(?:-\s+)?uses:\s*[A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)+"
    r"@[0-9a-f]{40}\s+#\s*v\d+\.\d+\.\d+$")


def is_mechanism(path):
    return any(p.search(path) for p in MECHANISM_PATTERNS)


def is_document(path):
    return path.endswith(".md")


def is_template_managed(path):
    if TEMPLATE_MANAGED_EXCLUDED.search(path):
        return False
    return any(p.search(path) for p in TEMPLATE_MANAGED_PATTERNS)


def changed_content_lines(diff_text):
    """追加・削除された行の本文（先行の +/- と前後の空白を除いたもの）。"""
    lines = []
    for line in diff_text.splitlines():
        if line.startswith(("+++", "---")):
            continue
        if line.startswith(("+", "-")):
            lines.append(line[1:].strip())
    return lines


def is_version_only_diff(diff_text):
    """差分の追加・削除行がすべて版数行なら True。差分が無ければ False。"""
    if diff_text is None:
        return False
    lines = changed_content_lines(diff_text)
    return bool(lines) and all(VERSION_LINE.match(line) for line in lines)


def judge(changed_files, template_sync=False, diff_text=None):
    """(exit_code, message) for a list of changed paths."""
    mechanism = [p for p in changed_files if is_mechanism(p)]
    documents = [p for p in changed_files if is_document(p)]
    if mechanism and not documents:
        if template_sync and changed_files and all(
            is_template_managed(p) for p in changed_files
        ):
            return 0, (
                "雛形伝播のため免除します（変更ファイルはすべて雛形管理ファイル: "
                f"{', '.join(changed_files)}）")
        if is_version_only_diff(diff_text):
            return 0, (
                "版数だけの差分のため免除します（変更行はすべて "
                "uses: <owner>/<action>@<SHA> # v<semver> の形: "
                f"{', '.join(changed_files)}）")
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


def diff_for_range(range_spec, root):
    result = subprocess.run(
        ["git", "diff", range_spec],
        cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        return None
    return result.stdout


def main(argv):
    range_spec = argv[1] if len(argv) > 1 else ""
    template_sync = os.environ.get("TEMPLATE_SYNC") == "true"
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
    diff_text = None
    if any(is_mechanism(p) for p in files) and not any(
        is_document(p) for p in files
    ):
        diff_text = diff_for_range(range_spec, root)
    code, message = judge(files, template_sync=template_sync, diff_text=diff_text)
    print(f"check_doc_accompaniment: {message}", file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
