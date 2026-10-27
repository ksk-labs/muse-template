#!/bin/sh
# Git フックの導入スクリプト
# scripts/hooks/ のフックを .git/hooks/ へコピーし、実行可能にする。
# 使い方: リポジトリのルートで `sh scripts/install-hooks.sh`
set -eu

repo_root=$(git rev-parse --show-toplevel)
cd "$repo_root"

for hook in pre-commit pre-push; do
    cp "scripts/hooks/$hook" ".git/hooks/$hook"
    chmod +x ".git/hooks/$hook"
    echo "導入しました: .git/hooks/$hook"
done

echo "完了。コミット時とプッシュ時に検査が走ります。"
