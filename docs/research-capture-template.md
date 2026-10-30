# 調査取得の雛形（research-capture-template）

人物・組織などの調査プロジェクトを始めるときに使う、資料取得の規律のスターター。新しい調査リポジトリを作ったら、この文書の内容をプロジェクト側の正本（例：`docs/capture-conventions.md`）として取り込み、チャンネルに合わせて調整してから取得を始める。

## なぜこの規律か（根拠）

- 主張の裏付けでは「出所の確かさ」と「内容の裏付け」を分ける。「公開した」「作った」という主張については、資料内の参照先（リンク、引用、言及先）こそが一次証拠そのものであり、参照先を取得しない記録は裏付けが自己申告止まりになる。
- 2026-10-30 の実例：ある調査で、チャンネルの初期設計に参照先の取得が入っておらず、確認済み範囲でもリンク先が未取得のまま統合されていた。抜けはチャンネルごとに起きうるため、取得の規律を最初から台帳スキーマと検証で固定する。

## 規約（取り込み先の正本になる部分）

### 定義

- **記録単位**：チャンネルごとの台帳に1行で記録する資料の単位（投稿、記事、リポジトリ、エピソード、動画、スライドデッキなど）。
- **参照先**：記録単位が指す先（本文中のリンク、概要欄・ショーノートのリンク、引用・言及された資料）。フィールド名は全台帳で `links` に統一する。
- **実質的な資料**：主張・発言として意味のあるもの（対象の主張、発表、方法論、経歴に関する事実を含むもの）。

### 台帳の共通スキーマ

記録単位はすべて、チャンネルごとの台帳（JSONL、1行1件）に次の必須項目で記録する。

| 項目 | 意味 |
| --- | --- |
| id | チャンネル内の一意識別子（status ID、URL、スラッグ等） |
| date | 資料の日付（利用者の現地時間、YYYY-MM-DD） |
| kind | 単位の種別（post、article、episode など） |
| substantive | 実質的な資料なら true（真偽値で書く） |
| source_id | 実質的な場合は情報源台帳の id、それ以外は null |
| gist | 内容の要旨 |
| links | 参照先の確認状態。**null = 未確認**、**[] = 確認済みで参照先なし**、**[URL, ...] = 記録した参照先の URL** |
| link_note | 任意。到達できなかった場合など、状態の注記 |

### 参照先の扱い（段階制）

1. すべての記録単位について、参照先を URL で記録する（省略表示のものは展開する）。
2. 開いて実在と内容を確認し、主張の裏付けに使えるものを情報源として登録するのは、**主張を支える参照先**に限る。対象自身の成果物は優先する。
3. 第三者の資料は URL とタイトルの記録までに留め、記録が内容に依拠する場合のみ中身まで確認する。
4. 到達できなかった参照先は、URL を links に記録し、link_note に状態を書く。「無い」と断定しない。

### 検証（ゲート）

- 統合前に、下記の検証スクリプトを台帳ごとに実行する。FAIL があれば統合を完了としない。FAIL 一覧はそのまま未完了の作業リストである。
- 検証の効き目自体は、評価関数の台帳（muse-workspace の `data/evaluators.json`）へ登録し、故障ケースで測り続ける（実装例：`x-ledger-link-check`）。

## 検証スクリプト（scripts/check_x_ledger.py として配置する）

```python
#!/usr/bin/env python3
"""調査の台帳（JSONL）の検証。取得の共通規約（docs/capture-conventions.md）の
スキーマを全チャンネルの台帳に適用する共通エンジン。

使い方: python3 scripts/check_x_ledger.py [台帳パス] [情報源パス] [--id-any]
省略時のパスはこのリポジトリの data/x-ledger.jsonl と data/sources.json。
id の形式はチャンネルごとに異なる：既定では数字の文字列（X の status ID）を
要求し、--id-any を付けると任意の文字列（URL やスラッグ）を許す。一意性は常に要求する。

検査する性質（docs/capture-conventions.md のスキーマが正）:
- 全行が JSON オブジェクトで、必須項目（id, date, kind, substantive,
  source_id, gist, links）を持つ
- id は数字の文字列で重複しない。date は実在する YYYY-MM-DD
- links は null（未確認）か、http(s) URL のリスト
- 実質的な投稿（substantive=true）は links が null であってはならず、
  source_id が情報源台帳に実在しなければならない
- 参照される source_id はすべて情報源台帳に実在する

終了コード: FAIL があれば 1、無ければ 0。実質的でない投稿の links=null は
未確認件数として数えて表示するが、FAIL にはしない。
"""
import json
import sys
from datetime import datetime
from pathlib import Path

REQUIRED = ["id", "date", "kind", "substantive", "source_id", "gist", "links"]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    id_any = "--id-any" in sys.argv
    ledger_path = Path(args[0]) if len(args) > 0 else root / "data" / "x-ledger.jsonl"
    sources_path = Path(args[1]) if len(args) > 1 else root / "data" / "sources.json"

    fails: list[str] = []
    source_ids: set[str] = set()
    try:
        raw_sources = json.loads(sources_path.read_text(encoding="utf-8"))["sources"]
        source_ids = {s["id"] for s in raw_sources if isinstance(s, dict) and s.get("id")}
        if not source_ids:
            fails.append("情報源台帳が空です（source_id の照合ができない）")
    except Exception as e:
        fails.append(f"情報源台帳が読めません: {e}")

    seen_ids: set[str] = set()
    total = 0
    substantive = 0
    pending_minor = 0

    for lineno, line in enumerate(ledger_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        total += 1
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            fails.append(f"L{lineno}: JSON として読めない ({e})")
            continue
        if not isinstance(r, dict):
            fails.append(f"L{lineno}: オブジェクトでない")
            continue
        missing = [k for k in REQUIRED if k not in r]
        if missing:
            fails.append(f"L{lineno}: 必須項目が無い: {', '.join(missing)}")
            continue
        rid = r["id"]
        if not (isinstance(rid, str) and rid) or (not id_any and not (isinstance(rid, str) and rid.isdigit())):
            fails.append(f"L{lineno}: id が数字の文字列でない: {rid!r}" if not id_any else f"L{lineno}: id が空でない文字列でない: {rid!r}")
        elif rid in seen_ids:
            fails.append(f"L{lineno}: id が重複している: {rid}")
        else:
            seen_ids.add(rid)
        date_ok = isinstance(r["date"], str) and len(r["date"]) == 10 \
            and r["date"][4] == "-" and r["date"][7] == "-"
        if date_ok:
            try:
                datetime.strptime(r["date"], "%Y-%m-%d")
            except ValueError:
                date_ok = False
        if not date_ok:
            fails.append(f"L{lineno}: date が YYYY-MM-DD 形式の実在する日付でない: {r['date']!r}")
        links = r["links"]
        if links is not None:
            if not isinstance(links, list) or not all(
                isinstance(u, str) and u.startswith(("http://", "https://")) for u in links
            ):
                fails.append(f"L{lineno} (id={rid}): links が URL のリストでない: {links!r}")
        if not isinstance(r["substantive"], bool):
            fails.append(f"L{lineno} (id={rid}): substantive が真偽値でない: {r['substantive']!r}")
        sid = r["source_id"]
        if sid is not None and source_ids and sid not in source_ids:
            fails.append(f"L{lineno} (id={rid}): source_id が情報源台帳に無い: {sid}")
        if r["substantive"] is True:
            substantive += 1
            if links is None:
                fails.append(f"L{lineno} (id={rid}): 実質的な投稿のリンク先が未確認 (links=null)")
            if sid is None:
                fails.append(f"L{lineno} (id={rid}): 実質的な投稿に source_id が無い")
        elif links is None:
            pending_minor += 1

    print(f"台帳 {total} 件（実質的 {substantive} 件）")
    print(f"実質的でない投稿のリンク未確認: {pending_minor} 件")
    if fails:
        print(f"FAIL {len(fails)} 件:")
        for f in fails:
            print(" -", f)
        return 1
    print("OK: 検証を通った")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

## 導入手順

1. この文書の「規約」をプロジェクトの正本文書として取り込み、チャンネル一覧と各台帳のパスを実態に合わせて書く。
2. 検証スクリプトを `scripts/` へ配置する。
3. チャンネルごとに台帳を作り、取得を始める。実質的な資料の参照先が未確認の間は検証が FAIL を返すのが正しい初期状態であり、その一覧が棚卸しの作業リストになる。
4. 評価関数の台帳へ登録する（故障ケースとハーネスのランナーが要る。実装例は muse-workspace の `data/evaluator-faults/x-ledger-link-check.json` と `scripts/evaluate_evaluators.py` の `run_x_ledger_case`）。
