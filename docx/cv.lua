--[[
  cv-converter が出力した HTML を pandoc で docx に変換するときのフィルター。
  style.css の見た目に近づけるための調整を行う。

  使い方:
    pandoc output.html -o output.docx \
      --lua-filter docx/cv.lua --reference-doc docx/reference.docx

  - 本文に見出し1があるときは、メタデータの title を消す（タイトルが2回出るのを防ぐ）
  - 見出し（class="subTitle"）の先頭に「◯」を付ける（CSS の .subTitle:before 相当）
  - class="signature" の中の段落に、右寄せ用の段落スタイル "Signature" を当てる
  - 表の列幅を、各列の文字量から決める（ブラウザの自動レイアウトに近づける）
  - 定義リスト（<dl>）の説明を字下げする
]]

local has_h1 = false

local function text_length(blocks)
  local n = 0
  pandoc.walk_block(pandoc.Div(blocks), {
    Str = function(s) n = n + utf8.len(s.text) end,
    Space = function() n = n + 1 end,
  })
  return n
end

-- 列幅: 各列の総文字数の平方根に比例させ、最小幅を保証する
local MIN_WIDTH = 0.08

local function column_widths(tbl)
  local ncols = #tbl.colspecs
  local totals = {}
  for i = 1, ncols do totals[i] = 1 end

  local function add_rows(rows)
    for _, row in ipairs(rows) do
      for i, cell in ipairs(row.cells) do
        if i <= ncols then
          totals[i] = totals[i] + text_length(cell.contents)
        end
      end
    end
  end

  add_rows(tbl.head.rows)
  for _, body in ipairs(tbl.bodies) do
    add_rows(body.head)
    add_rows(body.body)
  end
  add_rows(tbl.foot.rows)

  local weights, sum = {}, 0
  for i = 1, ncols do
    weights[i] = math.sqrt(totals[i])
    sum = sum + weights[i]
  end

  -- 最小幅を下回る列を最小幅に固定し、残りを再配分する
  local widths, fixed, rest = {}, 0, 0
  for i = 1, ncols do
    if weights[i] / sum < MIN_WIDTH then
      widths[i] = MIN_WIDTH
      fixed = fixed + MIN_WIDTH
    else
      rest = rest + weights[i]
    end
  end
  for i = 1, ncols do
    if not widths[i] then
      widths[i] = (1 - fixed) * weights[i] / rest
    end
  end
  return widths
end

return {
  {
    Header = function(h)
      if h.level == 1 then has_h1 = true end
      if h.classes:includes('subTitle') then
        h.content:insert(1, pandoc.Str('◯'))
      end
      return h
    end,

    Div = function(div)
      if div.classes:includes('signature') then
        div.attributes['custom-style'] = 'Signature'
        -- 中の Div をはがして、段落を直接 custom-style の Div に入れる
        local blocks = pandoc.List()
        for _, b in ipairs(div.content) do
          if b.t == 'Div' then
            blocks:extend(b.content)
          else
            blocks:insert(b)
          end
        end
        div.content = blocks
        return div
      end
    end,

    -- 定義リスト: 項目名と説明を段落にして、それぞれのスタイルを明示する
    -- （そのままだと説明が表の中で Compact スタイルになり、字下げされない）
    DefinitionList = function(dl)
      local blocks = pandoc.List()
      for _, item in ipairs(dl.content) do
        local term, defs = item[1], item[2]
        blocks:insert(pandoc.Div({ pandoc.Para(term) }, { ['custom-style'] = 'Definition Term' }))
        for _, def in ipairs(defs) do
          local paras = pandoc.List()
          for _, b in ipairs(def) do
            paras:insert(b.t == 'Plain' and pandoc.Para(b.content) or b)
          end
          blocks:insert(pandoc.Div(paras, { ['custom-style'] = 'Definition' }))
        end
      end
      return blocks
    end,

    Table = function(tbl)
      local widths = column_widths(tbl)
      for i, spec in ipairs(tbl.colspecs) do
        tbl.colspecs[i] = { spec[1], widths[i] }
      end
      return tbl
    end,
  },
  {
    Meta = function(meta)
      if has_h1 then meta.title = nil end
      return meta
    end,
  },
}
