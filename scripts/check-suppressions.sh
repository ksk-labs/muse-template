#!/bin/sh
# check-suppressions.sh: コメント規約（muse-workspace README「コメント」）の機械検査。
# 指定した差分範囲（または HEAD のツリー全体）の追加行を走査し、次の4クラスを
# 報告する。判定できるのはパターンの形状だけであり、コメントの意味の適否
# （コードの言い直し、回避策の正当化）は独立レビューの観点が担う（この
# スクリプトはそちらを代替しない）。
#   クラス1 抑制指定: 全行が対象。パターンに当たった行は、同じ行に課題等への
#     リンク（URL）がある場合を除き違反とし、リンク付きは警告とする
#   クラス2 TODO 系: コメント行のみ対象。TODO / FIXME / XXX / HACK を含む行は、
#     同じ行に URL がある場合を除き違反とし、リンク付きは警告とする
#   クラス3 バナー: コメント行で、マーカーを剥がした内容が英数字と日本語文字を
#     一切含まず長さ4以上（記号と空白のみ）なら違反とする。文字を含む区切り
#     見出しは対象外
#   クラス4 コメントアウトされたコード: 同一ファイル・行番号が連続するコメント
#     行のブロック内で「コードらしい行」が2行以上あり、そのうち「強い行」が
#     1行以上あれば、ブロック単位で違反1件とする。しきい値（2行・強い行の
#     要件）の根拠は muse-workspace README「コメント」の実測記録が正
#
# 使い方:
#   sh scripts/check-suppressions.sh [範囲]
#   範囲は git diff の範囲表記（例: origin/main..HEAD）。省略時は HEAD の
#   ツリー全体を走査する。範囲が明示されたのに使えない場合（force push で
#   before が到達不能になった等）は、ツリー走査へ切り替えず、範囲が使えない
#   旨を出力して終了コード 2 で終わる（黙って合格させない）。
# 終了コード: 0 = 違反なし（警告のみの場合を含む）, 1 = 違反あり, 2 = 実行エラー
# 例外と対象外の扱い:
#   - prettier-ignore はクラス1の対象パターンに含めない（規約の例外であるため）
#   - Markdown と JSON / JSONL（文書・データ）と、このスクリプト自体と、
#     data/evaluator-faults/ 配下は走査対象から除く
#   - クラス2〜4のコメント行の判定は拡張子で決める。# 形式: .py .sh .yaml .yml
#     .toml .rb .pl .bash。// ・ /* で始まる行と行頭 * の行: .js .ts .gs .mjs
#     .cjs .java .c .h .cpp .go .rs .php。それ以外の拡張子はクラス2〜4の
#     対象外（クラス1は全行のまま）
#   - ドキュメントコメントブロック（/** で始まるブロック）の内側の行は
#     クラス4では数えない。差分がブロックの途中から始まる場合（ブロックの
#     先頭行が継続行のとき）は、そのブロックをクラス4の判定対象にしない
#   - 「英数字と日本語文字」の文字種判定（クラス3と、クラス4の「文字を
#     含まない行は数えない」除外で共用）は、ガード（gh_api.py）と同一の
#     範囲（[0-9A-Za-z]、ひらがな、カタカナ、CJK 統合漢字）を UTF-8 の
#     バイト列で判定する。全角記号・罫線などの非 ASCII 記号は文字に
#     数えない。ロケールで結果が変わらないよう、awk の呼び出しには
#     LC_ALL=C を指定している

set -u

range="${1:-}"

repo_root=$(git rev-parse --show-toplevel 2>/dev/null) || {
    echo "check-suppressions: git リポジトリの中で実行してください" >&2
    exit 2
}
cd "$repo_root" || exit 2

mode="tree"
if [ -n "$range" ]; then
    if git diff "$range" >/dev/null 2>&1; then
        mode="diff"
    else
        echo "check-suppressions: 指定された範囲が使えません: $range" >&2
        exit 2
    fi
fi

# 走査対象のパス指定（除外を含む）を位置パラメータに組み立てる
set -- . ':(exclude)*.md' ':(exclude)*.json' ':(exclude)*.jsonl' ':(exclude)scripts/check-suppressions.sh' ':(exclude)data/evaluator-faults/*'

# 差分を「ファイル<TAB>新しい行番号<TAB>追加行の内容」のレコード列へ変換する。
# 行番号は @@ ヘッダーから追跡し、ブロックの連続性を実ファイルの行番号で
# 判定できるようにする（別ハンクの行を誤って結合しないため）。
diff_records_awk='
/^diff --git / { file = ""; next }
/^\+\+\+ \/dev\/null/ { file = ""; next }
/^\+\+\+ b\// { file = substr($0, 7); next }
/^@@ / {
    if (match($0, /\+[0-9]+/)) newno = substr($0, RSTART + 1, RLENGTH - 1) + 0
    next
}
/^\\/ { next }
/^-/ { next }
/^\+/ {
    if (file != "") {
        printf "%s\t%d\t%s\n", file, newno, substr($0, 2)
        newno++
    }
    next
}
{ next }
'

# レコード列を走査し、4クラスを判定する。報告は標準エラー出力へ出し、
# 標準出力には最終行として "RESULT <違反数> <警告数>" だけを出す。
scan_awk='
function trim(s) {
    sub(/^[ \t]+/, "", s)
    sub(/[ \t]+$/, "", s)
    return s
}
# 文字種の判定は UTF-8 のバイト列で行う。対象範囲はガード（gh_api.py の
# _COMMENT_TEXT_RE）と同一: [0-9A-Za-z]、ひらがな U+3040–U+309F、
# カタカナ U+30A0–U+30FF、CJK 統合漢字 U+4E00–U+9FFF。全角記号や罫線
# などの非 ASCII 記号は文字に数えない。UTF-8 では、これらの範囲は
# 先行バイトと第2バイトの組で一意に決まる（ひらがな・カタカナは
# E3 81–83、漢字は E4 B8–BF と E5–E9）。awk の呼び出し側で LC_ALL=C を
# 指定して文字列をバイト列として扱わせ、実行環境のロケールに結果が
# 依存しないようにしている。byte_table はバイト値 1–255 を順に並べた
# 文字列で、index() の戻り値がそのままバイト値になる。
function byte_at(s, i) {
    return index(byte_table, substr(s, i, 1))
}
function has_word(s,    n, i, b, b2) {
    n = length(s)
    for (i = 1; i <= n; i++) {
        b = byte_at(s, i)
        if (b >= 48 && b <= 57) return 1
        if (b >= 65 && b <= 90) return 1
        if (b >= 97 && b <= 122) return 1
        if (b == 227) {
            if (i < n) {
                b2 = byte_at(s, i + 1)
                if (b2 >= 129 && b2 <= 131) return 1
            }
        } else if (b == 228) {
            if (i < n) {
                b2 = byte_at(s, i + 1)
                if (b2 >= 184) return 1
            }
        } else if (b >= 229 && b <= 233) {
            return 1
        }
    }
    return 0
}
function char_len(s,    n, i, b, cnt) {
    n = length(s)
    cnt = 0
    for (i = 1; i <= n; i++) {
        b = byte_at(s, i)
        if (b < 128 || b >= 192) cnt++
    }
    return cnt
}
function is_banner(s) {
    if (char_len(s) < 4) return 0
    if (has_word(s)) return 0
    return 1
}
function style_of(f,    n, parts, e) {
    n = split(f, parts, "\\.")
    if (n < 2) return ""
    e = parts[n]
    if (e == "py" || e == "sh" || e == "yaml" || e == "yml" || e == "toml" || e == "rb" || e == "pl" || e == "bash") return "hash"
    if (e == "js" || e == "ts" || e == "gs" || e == "mjs" || e == "cjs" || e == "java" || e == "c" || e == "h" || e == "cpp" || e == "go" || e == "rs" || e == "php") return "slash"
    return ""
}
function flush_block() {
    if (block_open && !block_partial && block_codelike >= 2 && block_strong >= 1) {
        violations++
        printf "違反（コメントアウトされたコード）: %s:%d: %s\n", block_file, block_start, block_first > "/dev/stderr"
    }
    block_open = 0
    block_codelike = 0
    block_strong = 0
    block_first = ""
    block_partial = 0
}
BEGIN {
    byte_table = ""
    for (bi = 1; bi <= 255; bi++) byte_table = byte_table sprintf("%c", bi)
    pat1 = "eslint-disable|tslint:disable|@ts-ignore|@ts-nocheck|@ts-expect-error|type:[[:space:]]*ignore|mypy:[[:space:]]*ignore-errors|noqa|pylint:[[:space:]]*disable|shellcheck[[:space:]]+disable|nolint|@SuppressWarnings|istanbul[[:space:]]+ignore|v8[[:space:]]+ignore|c8[[:space:]]+ignore|pragma:[[:space:]]*no[[:space:]]*cover|@formatter:off"
    kw = "^(if|for|while|return|def|function|class|import|from|var|let|const|elif|else|switch|try|catch|throw|new|await|async|with|print|echo|local|export|fi|done|esac|then|do)([^A-Za-z0-9_]|$)"
    todo = "(^|[^A-Za-z0-9_])(TODO|FIXME|XXX|HACK)([^A-Za-z0-9_]|$)"
    violations = 0
    warnings = 0
    curfile = ""
    prevline = -1
    inblock = 0
    block_open = 0
    block_codelike = 0
    block_strong = 0
    block_partial = 0
    block_first = ""
    block_file = ""
    block_start = 0
}
{
    i1 = index($0, "\t")
    if (i1 == 0) next
    file = substr($0, 1, i1 - 1)
    rest = substr($0, i1 + 1)
    i2 = index(rest, "\t")
    if (i2 == 0) next
    lineno = substr(rest, 1, i2 - 1) + 0
    content = substr(rest, i2 + 1)

    if (file != curfile) {
        flush_block()
        inblock = 0
        curfile = file
        prevline = -1
    }

    if (content ~ pat1) {
        if (content ~ /https?:\/\//) {
            warnings++
            printf "警告（リンク付き抑制、レビューで判断）: %s: %s\n", file, content > "/dev/stderr"
        } else {
            violations++
            printf "違反（抑制指定）: %s: %s\n", file, content > "/dev/stderr"
        }
    }

    style = style_of(file)
    is_comment = 0
    is_doc = 0
    cont_start = 0
    c = ""

    if (style == "hash") {
        if (content ~ /^[ \t]*#/) {
            is_comment = 1
            c = trim(substr(content, index(content, "#") + 1))
        }
    } else if (style == "slash") {
        t = trim(content)
        if (inblock > 0) {
            is_comment = 1
            is_doc = (inblock == 2)
            has_close = (index(t, "*/") > 0)
            work = t
            if (work ~ /^\*/) work = trim(substr(work, 2))
            if (has_close) {
                cp = index(work, "*/")
                if (cp > 0) c = trim(substr(work, 1, cp - 1))
                inblock = 0
            } else {
                c = work
            }
        } else if (t ~ /^\/\//) {
            is_comment = 1
            c = trim(substr(t, 3))
        } else if (t ~ /^\/\*/) {
            is_comment = 1
            is_doc = (t ~ /^\/\*\*/)
            rest2 = substr(t, 3)
            if (is_doc && rest2 ~ /^\*/) rest2 = substr(rest2, 2)
            cp = index(rest2, "*/")
            if (cp > 0) {
                c = trim(substr(rest2, 1, cp - 1))
            } else {
                c = trim(rest2)
                inblock = is_doc ? 2 : 1
            }
        } else if (t ~ /^\*/) {
            is_comment = 1
            cont_start = 1
            c = trim(substr(t, 2))
            if (c ~ /\*\/$/) c = trim(substr(c, 1, length(c) - 2))
        }
    }

    if (is_comment) {
        if (!block_open || file != block_file || lineno != prevline + 1) {
            flush_block()
            block_open = 1
            block_file = file
            block_start = lineno
            block_partial = cont_start ? 1 : 0
            block_codelike = 0
            block_strong = 0
            block_first = ""
        }
        if (c ~ todo) {
            if (c ~ /https?:\/\//) {
                warnings++
                printf "警告（リンク付きTODO、レビューで判断）: %s: %s\n", file, content > "/dev/stderr"
            } else {
                violations++
                printf "違反（TODO系）: %s: %s\n", file, content > "/dev/stderr"
            }
        }
        if (is_banner(c)) {
            violations++
            printf "違反（バナー）: %s: %s\n", file, content > "/dev/stderr"
        }
        if (!is_doc) {
            excluded = 0
            if (c ~ /https?:\/\//) excluded = 1
            else if (c ~ /(SPDX|Copyright|copyright|COPYRIGHT|Licensed|licensed|License|license|LICENSE)/) excluded = 1
            else if (c ~ /^@/) excluded = 1
            else if (!has_word(c)) excluded = 1
            if (!excluded) {
                strong = 0
                last = substr(c, length(c), 1)
                if (last == ";" || last == "{" || last == "}") strong = 1
                if (!strong && match(c, /^[A-Za-z_$][A-Za-z0-9_$.]*(\[[^]]*\])?[ \t]*=/)) {
                    if (substr(c, RLENGTH + 1) !~ /^=/) strong = 1
                }
                if (!strong && c ~ /^[A-Za-z_$][A-Za-z0-9_$.]*\(.*\);?$/) strong = 1
                if (strong || c ~ kw) {
                    block_codelike++
                    if (strong) block_strong++
                    if (block_first == "") block_first = c
                }
            }
        }
    } else {
        flush_block()
    }
    prevline = lineno
}
END {
    flush_block()
    printf "RESULT %d %d\n", violations, warnings
}
'

if [ "$mode" = "diff" ]; then
    result=$(git diff --unified=0 --no-color "$range" -- "$@" 2>/dev/null | LC_ALL=C awk "$diff_records_awk" | LC_ALL=C awk "$scan_awk")
else
    result=$(git grep -n -I -e '^' HEAD -- "$@" 2>/dev/null | sed -E 's/^HEAD:([^:]*):([0-9]+):/\1\t\2\t/' | LC_ALL=C awk "$scan_awk")
fi

case "$result" in
    RESULT\ *) ;;
    *)
        echo "check-suppressions: 検査を実行できませんでした" >&2
        exit 2
        ;;
esac
counts=${result#RESULT }
violations=${counts%% *}
warnings=${counts##* }
case "$violations" in
    ''|*[!0-9]*)
        echo "check-suppressions: 検査結果を読み取れませんでした" >&2
        exit 2
        ;;
esac
case "$warnings" in
    ''|*[!0-9]*)
        echo "check-suppressions: 検査結果を読み取れませんでした" >&2
        exit 2
        ;;
esac

if [ "$violations" -gt 0 ]; then
    echo "check-suppressions: 違反が ${violations} 件見つかりました（警告 ${warnings} 件）。規約の例外に当たるかは muse-workspace README「コメント」を確認してください" >&2
    exit 1
fi

if [ "$warnings" -gt 0 ]; then
    echo "check-suppressions: リンク付きの抑制・TODO が ${warnings} 件あります（違反ではありません。レビューで根拠を確認してください）" >&2
fi

exit 0
