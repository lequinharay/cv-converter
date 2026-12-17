"""
docx 変換用のスタイル参照ファイル（docx/reference.docx）を作り直す。

pandoc の既定の reference.docx を元に、style.css の見た目に合わせて
スタイル（フォント・見出し・表の罫線・余白など）を書き換える。

使い方:
    python3 docx/build-reference.py

必要なもの: pandoc（既定の reference.docx を取り出すのに使う）
"""
import io
import os
import re
import subprocess
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'reference.docx')

FONT = 'Arial'              # 英数字。どの環境にもあるサンセリフ
FONT_JA = 'Yu Gothic'       # 和文。Windows / macOS（Office）にある和文ゴシック
BODY_SIZE = 16              # 半ポイント単位（16 = 8pt）。style.css の .wrapper（10px）相当
H1_SIZE = 32                # 16pt（2em）
H2_SIZE = 24                # 12pt（1.5em）
HEADER_FILL = 'AAAAAA'      # style.css の th の背景色
CELL_MARGIN = 100           # dxa（1/20pt）。style.css の td の padding 相当
PAGE_MARGIN = 851           # dxa。約15mm

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'


def replace_style(styles: str, style_id: str, new_xml: str) -> str:
    pattern = re.compile(
        r'<w:style\b[^>]*w:styleId="%s"[^>]*>.*?</w:style>' % re.escape(style_id), re.S)
    if pattern.search(styles):
        return pattern.sub(lambda _: new_xml, styles, count=1)
    return styles.replace('</w:styles>', new_xml + '</w:styles>')


def fonts() -> str:
    return (f'<w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" '
            f'w:eastAsia="{FONT_JA}" w:cs="{FONT}" />')


def patch_styles(styles: str) -> str:
    # 既定のフォント・文字サイズ・段落間隔
    styles = re.sub(
        r'<w:docDefaults>.*?</w:docDefaults>',
        lambda _: (
            '<w:docDefaults><w:rPrDefault><w:rPr>'
            f'{fonts()}<w:sz w:val="{BODY_SIZE}" /><w:szCs w:val="{BODY_SIZE}" />'
            '<w:lang w:val="en-US" w:eastAsia="ja-JP" w:bidi="ar-SA" />'
            '</w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="80" /></w:pPr></w:pPrDefault>'
            '</w:docDefaults>'),
        styles, count=1, flags=re.S)

    styles = replace_style(styles, 'BodyText', (
        '<w:style w:type="paragraph" w:styleId="BodyText">'
        '<w:name w:val="Body Text" /><w:basedOn w:val="Normal" />'
        '<w:link w:val="BodyTextChar" /><w:qFormat />'
        '<w:pPr><w:spacing w:before="0" w:after="100" /></w:pPr>'
        '</w:style>'))

    styles = replace_style(styles, 'Compact', (
        '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Compact">'
        '<w:name w:val="Compact" /><w:basedOn w:val="BodyText" /><w:qFormat />'
        '<w:pPr><w:spacing w:before="0" w:after="0" /></w:pPr>'
        '</w:style>'))

    # 見出し1: 中央寄せ・下線・太字なし（style.css の .title）
    styles = replace_style(styles, 'Heading1', (
        '<w:style w:type="paragraph" w:styleId="Heading1">'
        '<w:name w:val="heading 1" /><w:basedOn w:val="Normal" />'
        '<w:next w:val="BodyText" /><w:uiPriority w:val="9" /><w:qFormat />'
        '<w:pPr><w:keepNext /><w:keepLines /><w:jc w:val="center" />'
        '<w:spacing w:before="0" w:after="120" /><w:outlineLvl w:val="0" /></w:pPr>'
        f'<w:rPr>{fonts()}<w:color w:val="000000" /><w:u w:val="single" />'
        f'<w:sz w:val="{H1_SIZE}" /><w:szCs w:val="{H1_SIZE}" /></w:rPr>'
        '</w:style>'))

    # 見出し2: 太字（style.css の h2）
    styles = replace_style(styles, 'Heading2', (
        '<w:style w:type="paragraph" w:styleId="Heading2">'
        '<w:name w:val="heading 2" /><w:basedOn w:val="Normal" />'
        '<w:next w:val="BodyText" /><w:uiPriority w:val="9" /><w:unhideWhenUsed /><w:qFormat />'
        '<w:pPr><w:keepNext /><w:keepLines />'
        '<w:spacing w:before="240" w:after="100" /><w:outlineLvl w:val="1" /></w:pPr>'
        f'<w:rPr>{fonts()}<w:b /><w:bCs /><w:color w:val="000000" />'
        f'<w:sz w:val="{H2_SIZE}" /><w:szCs w:val="{H2_SIZE}" /></w:rPr>'
        '</w:style>'))

    # 日付・氏名・連絡先: 右寄せ（style.css の .signature）
    styles = replace_style(styles, 'Signature', (
        '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Signature">'
        '<w:name w:val="Signature" /><w:basedOn w:val="Normal" /><w:qFormat />'
        '<w:pPr><w:jc w:val="right" /><w:spacing w:before="0" w:after="0" /></w:pPr>'
        '</w:style>'))

    # 定義リスト（<dl>）: 項目名は太字にせず、説明は字下げ（ブラウザの既定表示）
    styles = replace_style(styles, 'DefinitionTerm', (
        '<w:style w:type="paragraph" w:customStyle="1" w:styleId="DefinitionTerm">'
        '<w:name w:val="Definition Term" /><w:basedOn w:val="Normal" />'
        '<w:next w:val="Definition" />'
        '<w:pPr><w:keepNext /><w:keepLines /><w:spacing w:before="60" w:after="0" /></w:pPr>'
        '</w:style>'))
    styles = replace_style(styles, 'Definition', (
        '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Definition">'
        '<w:name w:val="Definition" /><w:basedOn w:val="Normal" />'
        '<w:pPr><w:spacing w:before="0" w:after="0" /><w:ind w:left="480" /></w:pPr>'
        '</w:style>'))

    # 表: 全罫線・セル余白・上下中央、見出し行は灰色の背景で太字・中央寄せ
    border = 'w:val="single" w:sz="4" w:space="0" w:color="000000"'
    styles = replace_style(styles, 'Table', (
        '<w:style w:type="table" w:default="1" w:styleId="Table">'
        '<w:name w:val="Table" /><w:basedOn w:val="TableNormal" /><w:qFormat />'
        '<w:pPr><w:spacing w:before="0" w:after="0" /></w:pPr>'
        '<w:tblPr><w:tblInd w:w="0" w:type="dxa" />'
        '<w:tblBorders>'
        f'<w:top {border} /><w:left {border} /><w:bottom {border} />'
        f'<w:right {border} /><w:insideH {border} /><w:insideV {border} />'
        '</w:tblBorders>'
        '<w:tblCellMar>'
        f'<w:top w:w="{CELL_MARGIN}" w:type="dxa" /><w:left w:w="{CELL_MARGIN}" w:type="dxa" />'
        f'<w:bottom w:w="{CELL_MARGIN}" w:type="dxa" /><w:right w:w="{CELL_MARGIN}" w:type="dxa" />'
        '</w:tblCellMar></w:tblPr>'
        '<w:tcPr><w:vAlign w:val="center" /></w:tcPr>'
        '<w:tblStylePr w:type="firstRow">'
        '<w:pPr><w:jc w:val="center" /></w:pPr>'
        '<w:rPr><w:b /><w:bCs /></w:rPr>'
        f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{HEADER_FILL}" />'
        '<w:vAlign w:val="center" /></w:tcPr>'
        '</w:tblStylePr>'
        '</w:style>'))
    return styles


def patch_document(document: str) -> str:
    # 用紙 A4・余白約15mm
    sect = (
        '<w:sectPr>'
        '<w:pgSz w:w="11906" w:h="16838" />'
        f'<w:pgMar w:top="{PAGE_MARGIN}" w:right="{PAGE_MARGIN}" w:bottom="{PAGE_MARGIN}" '
        f'w:left="{PAGE_MARGIN}" w:header="425" w:footer="425" w:gutter="0" />'
        '</w:sectPr>')
    if '<w:sectPr' in document:
        return re.sub(r'<w:sectPr\b.*?</w:sectPr>', lambda _: sect, document, count=1, flags=re.S)
    return document.replace('</w:body>', sect + '</w:body>')


def main() -> None:
    default = subprocess.run(
        ['pandoc', '--print-default-data-file', 'reference.docx'],
        check=True, capture_output=True).stdout

    src = zipfile.ZipFile(io.BytesIO(default))
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename == 'word/styles.xml':
                data = patch_styles(data.decode('utf-8')).encode('utf-8')
            elif item.filename == 'word/document.xml':
                data = patch_document(data.decode('utf-8')).encode('utf-8')
            dst.writestr(item, data)
    print(f'wrote {OUT}')


if __name__ == '__main__':
    main()
