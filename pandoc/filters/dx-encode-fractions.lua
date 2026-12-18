local FRACTION_START = "[[*fs*]]"
local FRACTION_LINE = "[[*fl*]]"
local FRACTION_END = "[[*fe*]]"

local function is_digit(character)
  return character >= "0" and character <= "9"
end

local function parse_number(text, start)
  local position = start
  while is_digit(text:sub(position, position)) do
    position = position + 1
  end
  if position == start then
    return nil, start
  end

  if text:sub(position, position) == "." and is_digit(text:sub(position + 1, position + 1)) then
    position = position + 1
    while is_digit(text:sub(position, position)) do
      position = position + 1
    end
  end

  return text:sub(start, position - 1), position
end

local function encode_fractions_in_selection(text)
  local output = {}
  local position = 1

  while position <= #text do
    local encoded = false
    local previous = position > 1 and text:sub(position - 1, position - 1) or ""
    if is_digit(text:sub(position, position)) and not is_digit(previous) then
      local numerator, after_numerator = parse_number(text, position)
      if numerator and text:sub(after_numerator, after_numerator) == "/" then
        local denominator, after_denominator = parse_number(text, after_numerator + 1)
        local following = text:sub(after_denominator, after_denominator)
        if denominator and not is_digit(following) then
          output[#output + 1] = FRACTION_START .. numerator .. FRACTION_LINE .. denominator .. FRACTION_END
          position = after_denominator
          encoded = true
        end
      end
    end

    if not encoded then
      output[#output + 1] = text:sub(position, position)
      position = position + 1
    end
  end

  return table.concat(output)
end

function Str(el)
  el.text = encode_fractions_in_selection(el.text)
  return el
end
