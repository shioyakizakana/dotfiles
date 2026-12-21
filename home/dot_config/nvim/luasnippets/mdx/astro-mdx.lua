-- 各コンポーネント本体と props はサイト側で別途実装してください。
-- import は MDX の frontmatter の後、本文の前に記述してください。
-- fmt の {{ と }} はリテラルの { と } を表します。
local ls = require("luasnip")
local s = ls.snippet
local i = ls.insert_node
local c = ls.choice_node
local t = ls.text_node
local fmt = require("luasnip.extras.fmt").fmt
local rep = require("luasnip.extras").rep

return {
  s(
    {
      trig = "mdx-import",
      name = "Astroコンポーネントのimport",
      dscr = "コンポーネント名とimportパスを指定する",
    },
    fmt(
      [=[
import {} from "{}";
{}
]=],
      {
        i(1, "Callout"),
        i(2, "@/components/mdx/Callout.astro"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-component",
      name = "汎用コンポーネント",
      dscr = "開閉タグのコンポーネント名を連動させる",
    },
    fmt(
      [=[
<{}>

{}

</{}>
{}
]=],
      {
        i(1, "Component"),
        i(2, "本文"),
        rep(1),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-callout",
      name = "補足・注意ボックス",
      dscr = "種別・タイトル・本文を指定する",
    },
    fmt(
      [=[
<Callout type="{}" title="{}">

{}

</Callout>
{}
]=],
      {
        c(1, { t("note"), t("tip"), t("important"), t("warning"), t("caution") }),
        i(2, "補足情報"),
        i(3, "ここに本文を記述します。"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-figure",
      name = "キャプション付き画像",
      dscr = "公開画像URL・代替テキスト・画像寸法・説明",
    },
    fmt(
      [=[
<Figure
  src="{}"
  alt="{}"
  width={{{}}}
  height={{{}}}
  caption="{}"
/>
{}
]=],
      {
        i(1, "https://media.example.com/image.webp"),
        i(2, "画像の内容"),
        i(3, "1200"),
        i(4, "800"),
        i(5, "画像の説明"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-link-card",
      name = "リンクカード",
      dscr = "URL・タイトル・説明を明示的に指定する",
    },
    fmt(
      [=[
<LinkCard
  href="{}"
  title="{}"
  description="{}"
/>
{}
]=],
      {
        i(1, "https://example.com/"),
        i(2, "リンク先のタイトル"),
        i(3, "リンク先の概要"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-details",
      name = "折りたたみ",
      dscr = "詳細説明を開閉可能にする",
    },
    fmt(
      [=[
<Details summary="{}">

{}

</Details>
{}
]=],
      {
        i(1, "詳細を表示"),
        i(2, "ここに補足説明を記述します。"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-download",
      name = "ダウンロードカード",
      dscr = "公開配布ファイルへのリンクを表示する",
    },
    fmt(
      [=[
<DownloadCard
  href="{}"
  title="{}"
  description="{}"
/>
{}
]=],
      {
        i(1, "/downloads/sample.zip"),
        i(2, "配布ファイル"),
        i(3, "ZIP形式・内容の説明"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-video",
      name = "埋め込み動画",
      dscr = "動画URL・ポスター画像・説明",
    },
    fmt(
      [=[
<Video
  src="{}"
  poster="{}"
  caption="{}"
/>
{}
]=],
      {
        i(1, "https://media.example.com/video.webm"),
        i(2, "https://media.example.com/poster.webp"),
        i(3, "動画の説明"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-image-grid",
      name = "画像グリッド",
      dscr = "列数と子コンポーネントを指定する",
    },
    fmt(
      [=[
<ImageGrid columns={{{}}}>

{}

</ImageGrid>
{}
]=],
      {
        c(1, { t("2"), t("3"), t("4") }),
        i(
          2,
          '<Figure src="/images/sample.webp" alt="画像の内容" width={1200} height={800} caption="画像の説明" />'
        ),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-lightbox",
      name = "拡大表示対応画像",
      dscr = "サムネイルと拡大画像を指定する",
    },
    fmt(
      [=[
<LightboxImage
  src="{}"
  fullSrc="{}"
  alt="{}"
  width={{{}}}
  height={{{}}}
  caption="{}"
/>
{}
]=],
      {
        i(1, "https://media.example.com/thumbnail.webp"),
        i(2, "https://media.example.com/full.webp"),
        i(3, "作品の内容"),
        i(4, "800"),
        i(5, "1200"),
        i(6, "作品の説明"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-image-compare",
      name = "画像比較",
      dscr = "修正前後やラフ・完成の画像を比較する",
    },
    fmt(
      [=[
<ImageComparison
  beforeSrc="{}"
  beforeAlt="{}"
  beforeLabel="{}"
  afterSrc="{}"
  afterAlt="{}"
  afterLabel="{}"
/>
{}
]=],
      {
        i(1, "https://media.example.com/before.webp"),
        i(2, "修正前の画像の内容"),
        i(3, "ラフ"),
        i(4, "https://media.example.com/after.webp"),
        i(5, "修正後の画像の内容"),
        i(6, "完成"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-work-info",
      name = "制作環境・補足情報",
      dscr = "本文内に制作ソフト・キャンバス寸法・制作期間を表示する",
    },
    fmt(
      [=[
<WorkInfo
  software="{}"
  canvasWidth={{{}}}
  canvasHeight={{{}}}
  duration="{}"
/>
{}
]=],
      {
        i(1, "CLIP STUDIO PAINT"),
        i(2, "3000"),
        i(3, "4000"),
        i(4, "制作期間"),
        i(0),
      }
    )
  ),

  s(
    {
      trig = "mdx-content-warning",
      name = "閲覧注意",
      dscr = "表示上の注意喚起。アクセス制御ではない",
    },
    fmt(
      [=[
<ContentWarning summary="{}">

{}

</ContentWarning>
{}
]=],
      {
        i(1, "ネタバレを含みます"),
        i(2, "注意喚起の対象となる本文"),
        i(0),
      }
    )
  ),
}
