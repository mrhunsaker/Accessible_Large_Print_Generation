local M = {}
local ROMAN_VALUES = { I = 1, V = 5, X = 10, L = 50, C = 100, D = 500, M = 1000 }

function M.is_roman_numeral(text)
  if #text < 1 or #text > 8 then
    return false
  end
  return text:match("^[MCDXLVImcdxlvi]+$") ~= nil
end

function M.classify_page_number(text)
  text = text:gsub("^%s+", ""):gsub("%s+$", "")
  local first, second = text:match("^(%a?%d+%a?)%-(%a?%d+%a?)$")
  if first and second then
    return "range", text
  end
  if text:match("^%a?%d+%a?$") then
    return "arabic", text
  end
  if M.is_roman_numeral(text) then
    return "roman", text
  end
  return nil, nil
end

function M.roman_to_int(text)
  local total = 0
  local previous = 0
  for index = #text, 1, -1 do
    local value = ROMAN_VALUES[text:sub(index, index):upper()] or 0
    if value < previous then
      total = total - value
    else
      total = total + value
      previous = value
    end
  end
  return total
end

function M.sort_key_for(value, kind)
  if kind == "arabic" or kind == "range" then
    return tonumber(value:match("%d+"))
  end
  if kind == "roman" then
    return M.roman_to_int(value:upper())
  end
  return nil
end

function M.auto_tag_page_numbers(paragraphs)
  local result = {}
  local count = 0
  for _, text in ipairs(paragraphs) do
    if text:sub(1, 3) ~= "$pg" then
      local kind, value = M.classify_page_number(text)
      if kind then
        text = "$pg" .. value
        count = count + 1
      end
    end
    result[#result + 1] = text
  end
  return result, count
end

function M.manual_tag_page_number(text)
  if text:sub(1, 3) == "$pg" then
    return text
  end
  return "$pg" .. text
end

function M.format_tagged_page_number(text)
  return text:match("^%$pg(.+)$")
end

function M.validate_tagged_page_numbers(paragraphs)
  local entries = {}
  local previous_key = nil
  for _, text in ipairs(paragraphs) do
    if text:sub(1, 3) == "$pg" then
      local value = text:sub(4)
      local kind = M.classify_page_number(value)
      local sort_key = M.sort_key_for(value, kind)
      local in_order = previous_key == nil or sort_key == nil or sort_key >= previous_key
      entries[#entries + 1] = {
        index = #entries + 1,
        text = text,
        value = value,
        kind = kind,
        in_order = in_order,
      }
      if sort_key ~= nil then
        previous_key = sort_key
      end
    end
  end
  return entries
end

return M
