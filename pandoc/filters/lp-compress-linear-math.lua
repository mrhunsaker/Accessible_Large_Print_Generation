local THIN_SPACE = "\226\128\137"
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
