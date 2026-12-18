local M = {}
local THIN_SPACE = "\226\128\137"
local COMPARISON = {
  ["="] = true, ["≈"] = true, ["<"] = true, [">"] = true,
  ["≠"] = true, ["≤"] = true, ["≥"] = true,
}

function M.match_marker(token)
  local marker, rest = token:match("^(%a%a?[%.%)])(.*)$")
  if not marker then
    marker, rest = token:match("^(%d%d?[%.%)])(.*)$")
  end
  if not marker then
    return nil, nil
  end
  return marker, rest
end

function M.split_ordered(text)
  local segments = {}
  local current_marker = nil
  local current_words = {}

  local function flush()
    if current_marker then
      segments[#segments + 1] = { current_marker, table.concat(current_words, " ") }
    end
  end

  for token in (text .. " "):gmatch("(.-) ") do
    local marker, rest = M.match_marker(token)
    if marker then
      flush()
      current_marker = marker
      current_words = rest ~= "" and { rest } or {}
    elseif current_marker then
      current_words[#current_words + 1] = token
    end
  end
  flush()

  if #segments < 3 then
    return nil
  end
  return segments
end

function M.marker_sort_key(marker)
  local core = marker:sub(1, -2)
  local number = tonumber(core)
  if number then
    return number
  end
  return string.byte(core:lower(), 1) - string.byte("a", 1) + 1
end

function M.horizontal_list_to_vertical(text, mode, sort_ascending)
  mode = mode or "auto"
  local lines = nil
  if mode == "auto" or mode == "ordered" then
    local segments = M.split_ordered(text)
    if segments then
      if sort_ascending ~= false then
        table.sort(segments, function(a, b)
          return M.marker_sort_key(a[1]) < M.marker_sort_key(b[1])
        end)
      end
      lines = {}
      for _, segment in ipairs(segments) do
        lines[#lines + 1] = (segment[1] .. " " .. segment[2]):gsub("%s+$", "")
      end
    end
  end
  if not lines and mode == "spaced" then
    lines = {}
    for word in text:gmatch("[^ ]+") do
      lines[#lines + 1] = word
    end
  end
  if not lines and mode == "tabbed" then
    lines = {}
    for segment in (text .. "\t"):gmatch("(.-)\t") do
      if segment ~= "" then
        lines[#lines + 1] = segment
      end
    end
  end
  if not lines and mode ~= "auto" and mode ~= "ordered" and mode ~= "spaced" and mode ~= "tabbed" then
    error("unknown mode: " .. tostring(mode))
  end
  return lines
end

function M.compress_linear_math(text)
  local compact = text:gsub(" ", "")
  local output = {}
  for _, codepoint in utf8.codes(compact) do
    local character = utf8.char(codepoint)
    if COMPARISON[character] then
      if output[#output] ~= THIN_SPACE then
        output[#output + 1] = THIN_SPACE
      end
      output[#output + 1] = character
      output[#output + 1] = THIN_SPACE
    else
      output[#output + 1] = character
    end
  end
  return table.concat(output)
end

function M.type_fill_in_line(length)
  length = tonumber(length) or 8
  if length < 1 or length > 21 or length % 1 ~= 0 then
    error("length must be between 1 and 21")
  end
  return " " .. string.rep("_", length)
end

function M.substitute_fill_ins(text)
  local output = {}
  local position = 1
  while position <= #text do
    local character = text:sub(position, position)
    local previous = position > 1 and text:sub(position - 1, position - 1) or ""
    local next_character = text:sub(position + 1, position + 1)
    local is_tab = character == "\t"
    local is_single_underscore = character == "_"
      and not previous:match("[%w_]") and not next_character:match("[%w_]")
    if is_tab or is_single_underscore then
      local count = 0
      while position <= #text do
        character = text:sub(position, position)
        previous = position > 1 and text:sub(position - 1, position - 1) or ""
        next_character = text:sub(position + 1, position + 1)
        local tab = character == "\t"
        local underscore = character == "_"
          and not previous:match("[%w_]") and not next_character:match("[%w_]")
        if not tab and not underscore then
          break
        end
        count = count + 1
        position = position + 1
      end
      local replacements = {}
      for _ = 1, count do
        replacements[#replacements + 1] = "________"
      end
      output[#output + 1] = table.concat(replacements, ",")
    else
      output[#output + 1] = character
      position = position + 1
    end
  end
  return table.concat(output)
end

function M.format_exercise_levels(paragraphs)
  local result = { questions = 0, answers = 0, paragraphs = {} }
  for _, text in ipairs(paragraphs) do
    local converted = M.substitute_fill_ins(text)
    local question = converted:match("^%s*%d+[%.%s]") ~= nil
    local style = question and "List" or "List 2"
    if question then
      result.questions = result.questions + 1
    else
      result.answers = result.answers + 1
    end
    result.paragraphs[#result.paragraphs + 1] = { text = converted, style = style }
  end
  return result
end

return M
