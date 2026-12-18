local lp = require("lp_reference_pages")
local M = {}

M.DBT_CONTINUATION_CODE = "[[*lec*]]"
M.DBT_LETTER_SIGN_CODE = "[[*ii*]]"
local UEB_AMBIGUOUS_LOWER_ROMAN = { c = true, l = true, v = true }

function M.tag_value(value, translation)
  local kind = lp.classify_page_number(value)
  translation = (translation or "UEB"):upper()
  if kind == "range" then
    local _, finish = value:match("^(.-)-(.-)$")
    return value .. M.DBT_CONTINUATION_CODE .. finish
  end
  if kind == "roman" and value:match("^[mcdxlvi]+$") then
    if translation == "UEB" then
      if UEB_AMBIGUOUS_LOWER_ROMAN[value] then
        return value .. M.DBT_LETTER_SIGN_CODE
      end
      return value
    end
    return value .. M.DBT_LETTER_SIGN_CODE
  end
  return value
end

function M.auto_tag_page_numbers(paragraphs, translation)
  local result = {}
  local count = 0
  for _, text in ipairs(paragraphs) do
    if text:sub(1, 3) ~= "$pg" then
      local kind, value = lp.classify_page_number(text)
      if kind then
        text = "$pg" .. M.tag_value(value, translation)
        count = count + 1
      end
    end
    result[#result + 1] = text
  end
  return result, count
end

function M.manual_tag_page_number(text, translation)
  if text:sub(1, 3) == "$pg" then
    return text
  end
  local kind, value = lp.classify_page_number(text)
  if kind then
    return "$pg" .. M.tag_value(value, translation)
  end
  return "$pg" .. text
end

function M.format_tagged_page_number(text)
  return lp.format_tagged_page_number(text)
end

function M.validate_tagged_page_numbers(paragraphs)
  return lp.validate_tagged_page_numbers(paragraphs)
end

return M
