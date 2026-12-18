local STYLE_NAME = "BANA Braille Template Reference Page Number"

function Para(el)
  local text = pandoc.utils.stringify(el)
  local value = text:match("^%$pg(.+)$")
  if not value then
    return el
  end
  local styled_para = pandoc.Para({ pandoc.Str(value) })
  return pandoc.Div({ styled_para }, pandoc.Attr("", {}, { { "custom-style", STYLE_NAME } }))
end
