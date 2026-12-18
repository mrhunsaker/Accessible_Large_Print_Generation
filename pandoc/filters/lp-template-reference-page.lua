local function latex_escape(value)
  return value:gsub("([%%&_#{}])", "\\%1"):gsub("~", "\\textasciitilde{}"):gsub("%^", "\\textasciicircum{}")
end

local function reference_block(value, attributes)
  if FORMAT:match("latex") then
    return pandoc.RawBlock("latex", "\\PrintReferencePage{" .. latex_escape(value) .. "}")
  end
  local paragraph = pandoc.Para({pandoc.Str(value .. "\t" .. value)})
  return pandoc.Div({paragraph}, attributes or pandoc.Attr("", {}, {{"custom-style", "Print Pg Num"}}))
end

local function tagged_value(element)
  return pandoc.utils.stringify(element):match("^%$pg(.+)$")
end

function Para(element)
  local value = tagged_value(element)
  if value then
    return reference_block(value)
  end
end

function Div(element)
  local attributes = element.attr and element.attr.attributes or {}
  if attributes["custom-style"] == "Print Pg Num" then
    return reference_block(pandoc.utils.stringify(element), element.attr)
  end
end

function Table(element)
  if not FORMAT:match("latex") or not element.colspecs then
    return element
  end
  local count = #element.colspecs
  if count == 0 then
    return element
  end
  for _, spec in ipairs(element.colspecs) do
    spec[2] = 1 / count
  end
  return element
end
