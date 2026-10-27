# muse-template

新規リポジトリの雛形。役割はこれ1つだけ：新しいプロジェクトのリポジトリが、合意した規約と土台ファイルを持った状態で始まるようにすること。

## 使い方

1. ヘルパーの `create-from-template` でこのリポジトリから生成する（手順は接続文書 `custom.github-ksk-bot` の CONNECTOR.md）
2. プロジェクトの言語に合うバンドル（`ksk-muse-bot/muse-workspace` の `ecosystems/`）のファイルを、新しいリポジトリのルートへコピーする
3. 脆弱性アラートと自動セキュリティ修正を有効化する（生成では設定は複製されない）
4. この README を、プロジェクトの README に置き換える（雛形は `docs/readme-template.md`）
5. `docs/project-record.md` を作り、プロジェクトの目的と、このリポジトリの役割を書く

## 憲章（このリポジトリに置くもの・置かないもの）

置くものは、言語やプロジェクトに依らない土台だけ：

- 規約に沿った .gitignore、.env.example
- フック（scripts/hooks/）と導入スクリプト
- CI（.github/workflows/checks.yml、契約を検出して言語を振り分ける）
- Dependabot の土台（.github/dependabot.yml）
- ドキュメントの雛形（docs/ 配下の *-template.md）
- 環境セットアップの入口（scripts/setup-env.sh）

置かないもの：

- 言語の契約ファイル（.python-version、package.json など）。それらは言語バンドル側の担当で、選んだプロジェクトにだけ入る
- 運用スクリプト（監査など）。それは muse-workspace の担当
- 特定プロジェクトの記録や検証ファイル

ここを変更すると、将来作られる全リポジトリに効く。既存のリポジトリには自動では伝わらない（必要なら個別に反映する）。

## 規約の正本

コミット規約や構成の決まりごとは `ksk-muse-bot/muse-workspace` の README が正本。このリポジトリは、その実行に必要な土台ファイルの置き場である。
