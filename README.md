# muse-template

新規リポジトリの雛形。役割はこれ1つだけ：新しいプロジェクトのリポジトリが、合意した規約と土台ファイルを持った状態で始まるようにすること。

- 現在の版: v2.9.0（版の正は Git タグと CHANGELOG.md）

## 版管理

この雛形は SemVer で版管理し、変更履歴を CHANGELOG.md（Keep a Changelog の形式）に残す。版上げは手作業では行わない：release ワークフロー（.github/workflows/release.yml）が、最新のタグ以降に main へ入った Conventional Commits を分類して版を決め、CHANGELOG.md と冒頭の「現在の版」を更新し、タグを付ける。版の上げ幅が変更の格付けを宣言する：patch = 修正（そのまま伝えてよい）、minor = 改善（各プロジェクトで次に触れたとき、または記録した一括で取り込む）、major = 破壊的・様式変更（プロジェクトごとの判断が要る）。手作業でタグを付けたり、CHANGELOG.md の生成済みセクションを編集したりしないこと。週次監査は「最新のタグと main の先頭が一致しない」状態を検出し、版上げ漏れの安全網として働く。各プロジェクトは、採用した雛形の版をプロジェクト記録の「雛形バージョン」に記録する。

## 使い方

新しいプロジェクトはこのリポジトリから生成して始める。手順の正本は `ksk-muse-bot/muse-workspace` の README（「新しいプロジェクトを始める手順」）で、要点は：生成 → 選んだ言語バンドルのコピー → セキュリティ設定の有効化 → README の置き換えとプロジェクト記録の開始、の順である。

## 憲章（このリポジトリに置くもの・置かないもの）

置くものは、言語やプロジェクトに依らない土台だけ：

- 規約に沿った .gitignore、.env.example
- フック（scripts/hooks/）と導入スクリプト
- CI（.github/workflows/checks.yml、契約を検出して言語を振り分ける。actionlint の取得は $RUNNER_TEMP を使い、semgrep および Pysa (taint) は /opt/actions-runner/tools の共有 venv または $RUNNER_TEMP 配下に構築してディスク空き不足を防止する。actionlint の取得は curl -f で行い、HTTP エラーをダウンロード段階で検出する。秘密情報スキャンは gitleaks CLI を版と SHA-256 固定で取得して直接実行し、ライセンス判定を持つ Action 経由は使わない。版更新手順は checks.yml のコメントが正）
- コメント規約の機械検査のスクリプト（scripts/check-suppressions.sh。CI から呼び、抑制指定・TODO 系・バナー・コメントアウトされたコードを走査する）
- 差分連動の文書更新チェックのスクリプト（scripts/check_doc_accompaniment.py。CI から呼び、機構ファイルの変更に文書ファイルの同伴があるかを機械検査する。変更行がすべて uses: の SHA と版表記だけの「版数だけの差分」は、文書の同伴を免除する）
- feature map の生成器（scripts/generate_feature_map.py。リポジトリの構造から docs/feature-map.md を生成し、CI がその鮮度を照合する。走査対象からは .pytest_cache などのキャッシュディレクトリを除く）
- Dependabot の土台（.github/dependabot.yml）
- ドキュメントの雛形（docs/ 配下の *-template.md）
- エージェントへの常駐命令の骨格（AGENTS.md。冒頭に「適用フローの指定」節を持ち、生成されたプロジェクトが型に応じた進め方をここで固定する）
- 環境セットアップの入口（scripts/setup-env.sh）

置かないもの：

- 言語の契約ファイル（.python-version、package.json など）。それらは言語バンドル側の担当で、選んだプロジェクトにだけ入る
- 運用スクリプト（監査など）。それは muse-workspace の担当
- 特定プロジェクトの記録や検証ファイル

ここを変更すると、将来作られる全リポジトリに効く。既存のリポジトリには自動では伝わらない（必要なら個別に反映する）。

## 雛形伝播の免除

雛形からの同期（伝播）は、機構の文書が雛形側にあるため、同期先で文書を変更する必要がない。差分連動の文書更新チェックは、PR の head ブランチが `chore/template-propagation-` で始まり、変更ファイルがすべて雛形管理ファイル（`scripts/` 配下、checks.yml、dependabot.yml、.gitignore、.pyre_configuration、.pysa-models/、docs/research-capture-template.md。ただし scripts/line-count-baseline.json を除く）の場合に限り、文書の同伴が無くても合格とする。一覧に無いファイルが混ざれば通常どおり失敗する。決定は 2026-11-30（care-plan-gas の雛形伝播 PR #19 が文書更新チェックで失敗したことが発端）。

## 規約の正本

コミット規約や構成の決まりごとは `ksk-muse-bot/muse-workspace` の README が正本。このリポジトリは、その実行に必要な土台ファイルの置き場である。

CIはGitHub-hosted runner（ubuntu-latest）で実行します。
