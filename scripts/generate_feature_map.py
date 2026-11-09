#!/usr/bin/env python3
"""リポジトリの構造と README・docs から feature map（機能地図）を生成する。

生成物は docs/feature-map.md であり、手で編集しない。正はリポジトリの
実物（ファイル構成、README と docs の見出し、各スクリプトの docstring、
JSON データの説明）であり、本スクリプトがそれを決定的に一覧化する。
壁時計は使わないため、同じ入力からは同じ出力が得られ、--check で
鮮度を決定的に照合できる（変化駆動＋日次確認の前提）。

使い方:
  python3 scripts/generate_feature_map.py          生成して書き戻す
  python3 scripts/generate_feature_map.py --check  照合のみ（ずれれば終了コード 1）

標準ライブラリのみ・システム Python で動かす。リポジトリのルートで実行する。
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "docs" / "feature-map.md"
# .pytest_cache は pytest がリポジトリ直下へ作るキャッシュであり、
# リポジトリの実体ではないため走査対象から除く。
EXCLUDED_PARTS = {".git", "__pycache__", ".pytest_cache"}
# results.sarif は CI の gitleaks アクションがワークスペース直下へ出力する報告ファイルであり、
# リポジトリの実体ではないため走査対象から除く（鮮度チェックが CI でのみ常にずれる原因だった）。
EXCLUDED_NAMES = {"feature-map.md", "results.sarif"}
MAX_DESC = 120


def describe(path, rel):
    suffix = path.suffix.lower()
    try:
        if suffix == ".md":
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith("# "):
                    return line[2:].strip()[:MAX_DESC]
            return "（見出しなし）"
        if suffix == ".py":
            tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
            doc = ast.get_docstring(tree)
            if doc:
                return doc.strip().splitlines()[0].strip()[:MAX_DESC]
            return "（docstring なし）"
        if suffix == ".json":
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, dict):
                desc = data.get("description")
                if isinstance(desc, str) and desc:
                    return desc.strip().splitlines()[0][:MAX_DESC]
                keys = ", ".join(sorted(str(k) for k in data.keys())[:6])
                return f"キー: {keys}"[:MAX_DESC]
            if isinstance(data, list):
                return f"配列（{len(data)}件）"
            return "（JSON）"
        if suffix in (".sh", ".yml", ".yaml", ".toml", ".jsonc"):
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = line.strip().lstrip("#").strip()
                if stripped:
                    return stripped[:MAX_DESC]
            return "（内容なし）"
    except Exception as exc:
        return f"（抽出失敗: {type(exc).__name__}）"
    return "（説明の抽出対象外）"


def collect():
    files = []
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir():
            continue
        if EXCLUDED_PARTS & set(path.relative_to(ROOT).parts):
            continue
        if path.name in EXCLUDED_NAMES:
            continue
        rel = path.relative_to(ROOT).as_posix()
        files.append((rel, describe(path, rel)))
    return files


def headings_of(path):
    items = []
    if not path.is_file():
        return items
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("## "):
            items.append(line[3:].strip())
    return items


def render(files):
    repo = ROOT.name
    readme = ROOT / "README.md"
    if readme.is_file():
        for line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("# "):
                repo = line[2:].strip()
                break
    readme_heads = headings_of(ROOT / "README.md")
    groups = {}
    for rel, desc in files:
        top = rel.split("/")[0] if "/" in rel else "（ルート）"
        groups.setdefault(top, []).append((rel, desc))
    lines = [
        "# feature map（機能地図）",
        "",
        "このファイルは生成物である。生成は `scripts/generate_feature_map.py` が"
        "リポジトリの構造と README・docs から機械的に行う。手で編集しない。",
        "再生成: `python3 scripts/generate_feature_map.py`、照合のみ: 同スクリプトに `--check`。",
        "生成が決定的であるため、コードベースが変化したら再生成して差分を確認する"
        "（変化駆動）。あわせて日次確認（lauren-tan-toolstack-freshness-daily）が"
        "`--check` で鮮度を点検する。",
        "",
        f"- 対象リポジトリ: {repo}",
        f"- 収録ファイル数: {len(files)}",
        "",
        "## 主要機能（README の節見出し）",
        "",
    ]
    if readme_heads:
        for head in readme_heads:
            lines.append(f"- {head}（所在: README.md）")
    else:
        lines.append("- （README の節見出しなし）")
    lines.append("")
    lines.append("## 機能の一覧（所在別）")
    lines.append("")
    for top in sorted(groups):
        lines.append(f"### {top}")
        lines.append("")
        lines.append("| 機能名 | 所在 | 説明 |")
        lines.append("| --- | --- | --- |")
        for rel, desc in groups[top]:
            name = rel.rsplit("/", 1)[-1]
            safe = desc.replace("|", "｜")
            lines.append(f"| {name} | `{rel}` | {safe} |")
        lines.append("")
    lines.append("## docs の見出し索引")
    lines.append("")
    doc_files = [(rel, desc) for rel, desc in files if rel.startswith("docs/") and rel.endswith(".md")]
    if doc_files:
        for rel, desc in doc_files:
            lines.append(f"- {desc}（所在: `{rel}`）")
    else:
        lines.append("- （docs の文書なし）")
    lines.append("")
    return "\n".join(lines)


def main(argv):
    check_only = "--check" in argv
    rendered = render(collect())
    if check_only:
        current = OUT_PATH.read_text(encoding="utf-8") if OUT_PATH.is_file() else None
        if current != rendered:
            print(f"ずれがあります: {OUT_PATH.relative_to(ROOT)} は生成値と一致しません")
            return 1
        print(f"一致: {OUT_PATH.relative_to(ROOT)}")
        return 0
    OUT_PATH.write_text(rendered, encoding="utf-8")
    print(f"生成しました: {OUT_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
