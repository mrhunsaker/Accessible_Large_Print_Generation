local M = {}

M.DASHES = {
  long_dash = "―",
  em_dash = "—",
  en_dash = "–",
  minus_sign = "−",
  hyphen = "‐",
  nonbreaking_hyphen = "‑",
}
M.PRIMES = { single = "′", double = "″" }
M.COMPACT_FRACTIONS = {
  ["1/2"] = "½", ["1/3"] = "⅓", ["2/3"] = "⅔",
  ["1/4"] = "¼", ["3/4"] = "¾",
  ["1/5"] = "⅕", ["2/5"] = "⅖", ["3/5"] = "⅗", ["4/5"] = "⅘",
  ["1/6"] = "⅙", ["5/6"] = "⅚", ["1/7"] = "⅐",
  ["1/8"] = "⅛", ["3/8"] = "⅜", ["5/8"] = "⅝", ["7/8"] = "⅞",
  ["1/9"] = "⅑", ["1/10"] = "⅒",
}
M.FRACTION_START = "[[*fs*]]"
M.FRACTION_LINE = "[[*fl*]]"
M.FRACTION_END = "[[*fe*]]"

local function number_key(number)
  local value = tonumber(number)
  if value then
    return string.format("%.14g", value)
  end
  return tostring(number)
end

function M.insert_dash(kind)
  if not M.DASHES[kind] then
    error("unknown dash kind: " .. tostring(kind))
  end
  return M.DASHES[kind]
end

function M.insert_prime(kind)
  if not M.PRIMES[kind] then
    error("unknown prime kind: " .. tostring(kind))
  end
  return M.PRIMES[kind]
end

function M.insert_fraction(numerator, denominator)
  local key = number_key(numerator) .. "/" .. number_key(denominator)
  if M.COMPACT_FRACTIONS[key] then
    return M.COMPACT_FRACTIONS[key]
  end
  return M.FRACTION_START .. numerator .. M.FRACTION_LINE .. denominator .. M.FRACTION_END
end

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

function M.encode_fractions_in_selection(text)
  local output = {}
  local position = 1
  while position <= #text do
    local encoded = false
    local previous = position > 1 and text:sub(position - 1, position - 1) or ""
    if is_digit(text:sub(position, position)) and not is_digit(previous) then
      local numerator, after_numerator = parse_number(text, position)
      if numerator and text:sub(after_numerator, after_numerator) == "/" then
        local denominator, after_denominator = parse_number(text, after_numerator + 1)
        if denominator and not is_digit(text:sub(after_denominator, after_denominator)) then
          output[#output + 1] = M.FRACTION_START .. numerator .. M.FRACTION_LINE .. denominator .. M.FRACTION_END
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

return M
