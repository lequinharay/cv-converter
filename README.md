# Markdown to CV(Curriculum Vitae) HTML Converter

マークダウン形式で記述された職務経歴書テキストを構造解析（AST変換）し、キレイなレイアウトのHTMLファイルへ変換するCLIツールです。

## 特徴

- **構造認識パーサー**: 見出し（`#`, `##`）やリストインデントから構造化ツリー（AST）を構築。
- **柔軟なインデント制御**: CLIオプションで出力HTMLのインデント（スペース数やタブ）を自在に変更可能。
- **詳細ログ機能**: ASTの構築結果をツリー表示してマークダウンの解釈結果を確認可能。

## 動作要件

- Node.js (v18以上推奨)
- `tsx`（devDependencies に含まれる。初回に `npm install` を実行する）

## 使い方

### 基本コマンド

```bash
npx tsx converter.ts [input.md] [output.html] [options]
```

- 第1引数: 入力マークダウンファイルパス（省略時: `input.md`）
- 第2引数: 出力HTMLファイルパス（省略時: `output.html`）

出力HTMLは `<link rel="stylesheet" href="style.css">` で、同じディレクトリの `style.css` を読み込む。
スタイルの正本はこのリポジトリの [style.css](style.css)。変換後、出力HTMLと同じディレクトリにコピーすること。

```bash
cp style.css "$(dirname path/to/output.html)/"
```

### コマンド例

```bash
# デフォルト実行（input.md を読み込み output.html に出力）
npx tsx converter.ts

# 入出力ファイルを指定
npx tsx converter.ts resume.md index.html

# インデントをスペース2個に変更
npx tsx converter.ts resume.md index.html -i 2

# インデントにタブ文字を使用し、ASTログを表示
npx tsx converter.ts -v --indent tab
```

## CLI オプション

| オプション | 短縮形 | 説明 | デフォルト |
| --- | --- | --- | --- |
| `--indent <num\|tab>` | `-i` | 出力HTMLのインデントを指定（数値または `tab`） | `4` (スペース4個) |
| `--title <text>` | `-t` | HTML の `<title>` を指定します。ブラウザで PDF に保存するときの既定のファイル名になります（本文の見出しは変わりません） | 見出し1の文字列 |
| `--verbose` | `-v` | AST構造のログを出力します | `false` |
| `--help` | `-h` | ヘルプメッセージを表示します | - |

## 入力マークダウンの記述例

```markdown
# 職務経歴書

## {Signature}
* 2026/07/24 現在
* 山田 太郎
* <yamada@example.com>

## 職務経歴
* {table-header}
  * 参加期間
  * 業務内容
  * 環境・言語など
  * 職位など
* {table-body}
  * {row}
    * 2023年4月~現在
    * {paragraph}
      * 株式会社サンプル
      * 【担当フェーズ】開発リーダー
    * TypeScript, React, Node.js
    * 正社員
```

## 別ファイルの取り込み（include）

`{include path}` の行（`* {include path}` も可）は、指定したファイルの中身に置き換えてから解析します。
経歴が複数の職域にまたがり、強調する職域ごとに版を分けたいときなど、共通部分を1か所で管理できます。

- `path` は、include を書いたファイルのディレクトリからの相対パス
- 取り込んだ各行の先頭に、include 行の字下げを付け足す（表の `{table-body}` に `{row}` を差し込める）
- 入れ子の include も可。循環している場合はエラー

`resume_variant-a.md`:

```markdown
# 職務経歴書

{include common/signature.md}

## 職務経歴
* {table-header}
    * 参加期間
    * 業務内容
    * 環境・言語など
    * 職位など
* {table-body}
    * {include rows/sample-inc.md}
    * {include rows/example-llc.md}
```

`rows/sample-inc.md`（字下げは0から書く）:

```markdown
* {row}
    * 2023年4月~現在
    * {paragraph}
        * 株式会社サンプル
    * TypeScript, React, Node.js
    * 正社員
```

## docx への変換（pandoc）

出力 HTML は pandoc で docx に変換できる。`docx/` のフィルターとスタイル参照ファイルを使うと、`style.css` の見た目（表の罫線・列幅、見出し、右寄せの日付欄など）に近づく。

```bash
pandoc output.html -o output.docx \
  --lua-filter docx/cv.lua \
  --reference-doc docx/reference.docx
```

- `docx/cv.lua`：タイトルの重複を消す、見出しに「◯」を付ける、表の列幅を各列の文字量から決める、など
- `docx/reference.docx`：フォント・文字サイズ・表の罫線・用紙（A4）などのスタイル。`docx/build-reference.py` で作る

スタイルを変えるときは `docx/build-reference.py` の設定を直し、作り直す。

```bash
python3 docx/build-reference.py
```

## ライセンス

[MIT License](LICENSE)