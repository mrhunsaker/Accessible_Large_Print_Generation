local TRANSLATION = (os.getenv("LP_TRANSLATION") or "UEB"):upper()
local HYPHEN = "-"
local EN_DASH = "\226\128\147"
local EM_DASH = "\226\128\148"
local PRIME = "\226\128\178"
local DOUBLE_PRIME = "\226\128\179"

local function dash_class(character)
  if character == HYPHEN then return "h" end
  if character == EN_DASH then return "n" end
  if character == EM_DASH then return "m" end
  return nil
end

local function collapse_dash_runs(text)
  local output = {}
  local previous_class = nil
  for _, codepoint in utf8.codes(text) do
    local character = utf8.char(codepoint)
    local class = dash_class(character)
    if not (class and class == previous_class) then
      output[#output + 1] = character
    end
    previous_class = class
  end
  return table.concat(output)
end

local function convert_primes(text)
  text = text:gsub("(%d)'", "%1" .. PRIME)
  text = text:gsub('(%d)"', "%1" .. DOUBLE_PRIME)
  return text
end

local function starts_with_dash(text)
  if text:sub(1, 1) == HYPHEN then return true end
  local first = text:sub(1, 3)
  return first == EN_DASH or first == EM_DASH
end

local function ends_with_dash(text)
  if text:sub(-1) == HYPHEN then return true end
  local last = text:sub(-3)
  return last == EN_DASH or last == EM_DASH
end

local function clean_inlines(inlines)
  local output = pandoc.List()
  for index, inline in ipairs(inlines) do
    if inline.t == "Space" then
      local previous = output[#output]
      local next_inline = inlines[index + 1]
      local drop = false
      if TRANSLATION == "EBAE" then
        if previous and previous.t == "Str" and ends_with_dash(previous.text) then
          drop = true
        elseif next_inline and next_inline.t == "Str" and starts_with_dash(next_inline.text) then
          drop = true
        end
      end
      if not drop then
        output:insert(inline)
      end
    else
      output:insert(inline)
    end
  end
  while #output > 0 and output[1].t == "Space" do
    output:remove(1)
  end
  while #output > 0 and output[#output].t == "Space" do
    output:remove(#output)
  end
  return output
end

function Str(el)
  el.text = collapse_dash_runs(el.text)
  el.text = el.text:gsub(" +", " ")
  el.text = convert_primes(el.text)
  return el
end

function SmallCaps(el)
  return pandoc.Str(string.upper(pandoc.utils.stringify(el)))
end

function Para(el)
  el.content = clean_inlines(pandoc.List(el.content))
  return el
end

function Plain(el)
  el.content = clean_inlines(pandoc.List(el.content))
  return el
end
