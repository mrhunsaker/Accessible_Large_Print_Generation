local function format_spelling_list(text)
  if text:match("^%s*$") then
    return text
  end
  return text .. "  " .. text
end

local function transform(el)
  local text = pandoc.utils.stringify(el)
  local converted = format_spelling_list(text)
  if converted == text then
    return el
  end
  if el.t == "Plain" then
    return pandoc.Plain({ pandoc.Str(converted) })
  end
  return pandoc.Para({ pandoc.Str(converted) })
end

function Para(el)
  return transform(el)
end

function Plain(el)
  return transform(el)
end
