local M = {}

local function is_roman_numeral(text)
  return #text >= 1 and #text <= 8 and text:match("^[MCDXLVImcdxlvi]+$") ~= nil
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

local function tag_number(number)
  if number:sub(1, 3) == "$pg" then
    return number
  end
  local kind, value = classify_page_number(number)
  if kind then
    return "$pg" .. value
  end
  return number
end

function M.add_pg_tags_to_xml(xml_text)
  local tag = "[pP][aA][gG][eE][nN][uU][mM]"
  xml_text = xml_text:gsub("(<" .. tag .. "[^>]*>)([^<]+)(</" .. tag .. "[^>]*>)", function(open_tag, number, close_tag)
    return open_tag .. tag_number(number) .. close_tag
  end)
  xml_text = xml_text:gsub("(<" .. tag .. "[^>]*[vV][aA][lL][uU][eE]=\")([^\"]+)(\")", function(prefix, number, suffix)
    return prefix .. tag_number(number) .. suffix
  end)
  return xml_text
end

local function split_lines(text)
  local lines = {}
  local start = 1
  while true do
    local newline = text:find("\n", start, true)
    if not newline then
      lines[#lines + 1] = text:sub(start)
      return lines
    end
    lines[#lines + 1] = text:sub(start, newline - 1)
    start = newline + 1
  end
end

function M.fix_text_file_paragraphs(text)
  text = text:gsub("\r\n", "\n"):gsub("\r", "\n")
  local paragraphs = {}
  local current = {}

  local function flush_current()
    if #current > 0 then
      paragraphs[#paragraphs + 1] = table.concat(current, " ")
      current = {}
    end
  end

  for _, line in ipairs(split_lines(text)) do
    if line:match("^%s*$") then
      flush_current()
      paragraphs[#paragraphs + 1] = ""
    else
      current[#current + 1] = line:gsub("^%s+", ""):gsub("%s+$", "")
    end
  end
  flush_current()

  local collapsed = {}
  local previous_blank = false
  for _, paragraph in ipairs(paragraphs) do
    local blank = paragraph == ""
    if not blank or not previous_blank then
      collapsed[#collapsed + 1] = paragraph
    end
    previous_blank = blank
  end
  return table.concat(collapsed, "\n")
end

return M
