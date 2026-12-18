local QUESTION_STYLE = "List"
local ANSWER_STYLE = "List 2"
local FILL_IN_LENGTH = tonumber(os.getenv("LP_FILL_IN_LENGTH") or "8") or 8
if FILL_IN_LENGTH < 1 or FILL_IN_LENGTH > 21 or FILL_IN_LENGTH % 1 ~= 0 then
  FILL_IN_LENGTH = 8
end
local FILL_IN = string.rep("_", FILL_IN_LENGTH)

local function is_word_byte(character)
  return character:match("[%w_]") ~= nil
end

local function is_fill_in_character(text, position)
  local character = text:sub(position, position)
  if character == "\t" then
    return true
  end
  if character ~= "_" then
    return false
  end
  local previous = position > 1 and text:sub(position - 1, position - 1) or ""
  local next_character = text:sub(position + 1, position + 1)
  return not is_word_byte(previous) and not is_word_byte(next_character)
end

local function substitute_fill_ins(text)
  local output = {}
  local position = 1

  while position <= #text do
    if is_fill_in_character(text, position) then
      local count = 0
      while position <= #text and is_fill_in_character(text, position) do
        count = count + 1
        position = position + 1
      end
      local replacements = {}
      for _ = 1, count do
        replacements[#replacements + 1] = FILL_IN
      end
      output[#output + 1] = table.concat(replacements, ",")
    else
      output[#output + 1] = text:sub(position, position)
      position = position + 1
    end
  end

  return table.concat(output)
end

local function transform(el)
  local text = pandoc.utils.stringify(el)
  if text:match("^%s*$") then
    return el
  end
  local converted = substitute_fill_ins(text)
  local style = converted:match("^%s*%d+[%.%s]") and QUESTION_STYLE or ANSWER_STYLE
  local paragraph = pandoc.Para({ pandoc.Str(converted) })
  return pandoc.Div({ paragraph }, pandoc.Attr("", {}, { { "custom-style", style } }))
end

function Para(el)
  return transform(el)
end

function Plain(el)
  return transform(el)
end
