local COMPARISON = {
  ["="] = true,
  ["≈"] = true,
  ["<"] = true,
  [">"] = true,
  ["≠"] = true,
  ["≤"] = true,
  ["≥"] = true,
}

local function compress_linear_math(text)
  local characters = {}
  for _, codepoint in utf8.codes(text) do
    characters[#characters + 1] = utf8.char(codepoint)
  end

  local output = {}
  for index, character in ipairs(characters) do
    if character == " " then
      local previous = characters[index - 1] or ""
      local next_character = characters[index + 1] or ""
      if COMPARISON[previous] or COMPARISON[next_character] then
        output[#output + 1] = character
      end
    else
      output[#output + 1] = character
    end
  end

  return table.concat(output)
end

local function transform(el)
  local text = pandoc.utils.stringify(el)
  local converted = compress_linear_math(text)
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
