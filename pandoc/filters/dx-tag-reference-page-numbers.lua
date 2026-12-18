local CONTINUATION_CODE = "[[*lec*]]"
local LETTER_SIGN_CODE = "[[*ii*]]"
local translation = (os.getenv("LP_TRANSLATION") or "UEB"):upper()
local UEB_AMBIGUOUS_LOWER_ROMAN = { c = true, l = true, v = true }

local function is_roman_numeral(text)
  if #text < 1 or #text > 8 then
    return false
  end
  return text:match("^[MCDXLVI]+$") ~= nil or text:match("^[mcdxlvi]+$") ~= nil
end

local function classify_page_number(text)
  text = text:gsub("^%s+", ""):gsub("%s+$", "")
  local first, second = text:match("^(%a?%d+%a?)%-(%a?%d+%a?)$")
  if first and second then
    return "range", text
  end
  if text:match("^%a?%d+%a?$") then
    return "arabic", text
  end
  if is_roman_numeral(text) then
    return "roman", text
  end
  return nil, nil
end

local function tag_value(value, kind)
  if kind == "range" then
    local _, finish = value:match("^(.-)-(.-)$")
    return value .. CONTINUATION_CODE .. finish
  end

  if kind == "roman" and value:match("^[mcdxlvi]+$") then
    if translation == "UEB" then
      if UEB_AMBIGUOUS_LOWER_ROMAN[value] then
        return value .. LETTER_SIGN_CODE
      end
      return value
    end
    return value .. LETTER_SIGN_CODE
  end

  return value
end

local function transform(el)
  local text = pandoc.utils.stringify(el)
  if text:sub(1, 3) == "$pg" then
    return el
  end
  local kind, value = classify_page_number(text)
  if not kind then
    return el
  end
  local tagged = pandoc.Str("$pg" .. tag_value(value, kind))
  if el.t == "Plain" then
    return pandoc.Plain({ tagged })
  end
  return pandoc.Para({ tagged })
end

function Para(el)
  return transform(el)
end

function Plain(el)
  return transform(el)
end
