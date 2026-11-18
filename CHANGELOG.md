# 変更履歴

このリポジトリ（雛形）の変更履歴。書式は Keep a Changelog の形式に沿い、版はセマンティック バージョニング（SemVer）で付ける。

版の上げ幅が、その変更の格付け（伝播の区分）を宣言する：

- patch（例: 1.0.0 → 1.0.1）= 修正。そのまま既存プロジェクトへ伝えてよい変更
- minor（例: 1.0.0 → 1.1.0）= 改善。各プロジェクトで次に触れたとき、または記録した一括で取り込む変更
- major（例: 1.0.0 → 2.0.0）= 破壊的・様式変更。プロジェクトごとの判断が要る変更

各版のセクションは release ワークフローが自動生成する（最新のタグ以降のコミット題名をそのまま並べたもの）。Unreleased セクションは置かず、main への push はすべて分類のうえで版として発行される。生成済みのセクションは手で編集しない。

## [2.9.0] - 2026-11-18

- Merge pull request #12 from ksk-muse-bot/hybrid-flow-h1-template
- fix: レビュー指摘の文言を修正（アプリ型の定義の句、検証状態コメントの既存文への限定）
- fix: レビュー指摘の文言を修正（maintain の登録先のラベル文、AGENTS.md の定義文の注記）
- feat: 検証状態へ継続運用とインターフェースの実行可能チェックの項目を追加

## [2.8.0] - 2026-11-14

- Merge pull request #11 from ksk-muse-bot/docs/app-type
- docs: 雛形自身のプロジェクト記録を除去し関門の是正に合わせる
- docs: 雛形自身のプロジェクト記録を追加し関門のアプリ型判定に対応
- feat: プロジェクト記録雛形へ検証状態の必須節を追加
- feat: AGENTS.md 骨格へアプリ型を追加

## [2.7.0] - 2026-11-11

- docs: 憲章の収録物一覧へ AGENTS.md 骨格を追記
- feat: プロジェクト記録雛形へ適用フローのポインタと再開点の明記を追加
- feat: AGENTS.md 雛形へ適用フローの指定節を追加
- Merge pull request #10 from ksk-muse-bot/fix/actionlint-curl-f
- docs: README の CI 項目へ actionlint 取得の curl -f を追記
- fix: actionlint 取得の curl に -f を付ける
- Merge pull request #9 from ksk-muse-bot/retro-pytest-cache
- docs: 憲章の収録物一覧へ feature map 生成器を追記
- fix: feature-map 生成器の除外対象へ .pytest_cache を追加
- Merge pull request #8 from ksk-muse-bot/feat/stage3-chunk3-record-separation
- docs: プロジェクト記録雛形に常駐指示と履歴の分離の読み方を加える
- feat: 差分連動の文書更新チェックを追加
- feat: 差分連動の文書更新チェックを追加

## [2.6.0] - 2026-11-07

- fix(scripts): feature map 鮮度チェックが CI でのみ失敗する問題を修正
- ci: add concurrency to checks workflow
- fix(scripts): test_line_counts.py を pytest 入口つき版へ是正
- ci: checks に feature map の鮮度チェック工程を追加
- docs: feature map を生成して収録
- feat: feature map 生成器 generate_feature_map.py を収録
- ci: release ワークフローを削除（VM＋API へ移行）

## [2.5.1] - 2026-11-06

- ci: checks を self-hosted (muse-vm) へ切替
- ci: actionlint に self-hosted ラベル muse-vm を宣言する設定を追加

## [2.5.0] - 2026-11-03

- feat: 行数チェックを改正（ラチェットに理由・出所を必須化し例外登録を追加）

## [2.4.0] - 2026-11-03

- feat: 行数チェック（目安・上限・ラチェット）を CI へ追加

## [2.3.9] - 2026-11-03

- fix: 雛形 AGENTS.md に雛形自身の記録の所在を注記

## [2.3.8] - 2026-11-02

- ci: GitHub Actions のメジャー版を一括更新

## [2.3.7] - 2026-11-02

- docs: リリース手順へ群れ検証と進行管理の段を追加

## [2.3.6] - 2026-11-02

- docs: リリースと QA の自動化手順を追加

## [2.3.5] - 2026-11-02

- fix(ci): 抑制スキャンで before を取得し範囲不能を明示エラー化

## [2.3.4] - 2026-11-02

- fix(ci): checks ジョブに pull-requests: read を追加

## [2.3.3] - 2026-11-02

- fix(dependabot): cooldown を追加し semgrep の指摘を解消する

## [2.3.2] - 2026-11-02

- fix: dependabot.yml 冒頭の平文説明をコメント化

## [2.3.1] - 2026-11-02

- fix: 抑制指定スキャン（コメント規約）の CI ステップを復旧

## [2.3.0] - 2026-11-02

- feat: checks.yml へデータフロー解析（Pysa）の taint ジョブを追加

## [2.2.0] - 2026-11-02

- feat: コメント規約の抑制指定スキャンを追加

## [2.1.1] - 2026-10-30

- fix: 調査取得の雛形の検証スクリプトを現行版へ更新

## [2.1.0] - 2026-10-30

- feat: 調査取得の雛形（台帳スキーマ・参照先の段階制・検証スクリプト）を追加

## [2.0.5] - 2026-10-29

- docs: 決定記録テンプレートに様式の根拠（ADRとの関係）を明記

## [2.0.4] - 2026-10-29

- fix: pre-push のスキャン失敗時の文面を検出と区別

## [2.0.3] - 2026-10-29

- fix: pre-push の秘密スキャンを履歴全体が対象のサブコマンドへ是正

## [2.0.2] - 2026-10-28

- fix: BREAKING CHANGEのフッタ判定を空行以降のコロンつき行に限定

## [2.0.1] - 2026-10-28

- fix: リリース分類のmajor判定から題名の文字列一致を外す

## [2.0.0] - 2026-10-28

- docs: 変更履歴の1.0.0に遡及定義の注記を追加
- docs: AGENTS.md雛形に骨格である旨を明記
- fix: リリース分類でBREAKING CHANGEフッタも見る

## [1.5.0] - 2026-10-28

- feat: プロジェクト記録テンプレートに評価関数の記入欄を追加

## [1.4.0] - 2026-10-28

- feat: プロジェクト記録テンプレートに保留事項の配線欄を追加する

## [1.3.3] - 2026-10-27

- chore: commit-msg の秘密パターンを正本から再生成

## [1.3.2] - 2026-10-27

- chore: commit-msg の秘密パターンを正本から再生成

## [1.3.1] - 2026-10-27

- refactor: commit-msg の秘密パターンを生成ブロック化

## [1.3.0] - 2026-10-27

- feat: commit-msgフックに秘密情報の混入チェックを追加

## [1.2.1] - 2026-10-27

- fix: releaseワークフローの同時実行を直列化

## [1.2.0] - 2026-10-27

- chore: フック導入スクリプトがcommit-msgも導入するよう更新
- feat: コミットメッセージを検証するcommit-msgフックを追加

## [1.1.0] - 2026-10-27

- feat: 版上げを自動化するreleaseワークフローを追加
- docs: 変更履歴の生成方法を明記
- docs: 版管理の自動化をREADMEに明記

## [1.0.0] - 2026-10-28

版管理の開始点（基準版）。この時点の雛形の内容を、最初の正式な版とする。この版は版管理の開始にあたって 2026-10-28 に遡及的に定義した基準版であり、日付が 1.3.x 系（2026-10-27）より後になっているのはそのためである。

### 追加

- 土台ファイル一式（.gitignore、.env.example、.editorconfig）
- ドキュメントの雛形（プロジェクト記録、決定記録、調査レポート、プロジェクト README の骨格）
- AGENTS.md の骨格（プロジェクトの常駐命令の雛形）
- CI（.github/workflows/checks.yml）と Git フック（scripts/hooks/）、導入スクリプト
- Dependabot の土台（.github/dependabot.yml）
- 環境セットアップの入口（scripts/setup-env.sh）
