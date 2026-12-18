local LOWERCASE_WORDS = {
  ["a"] = true, ["an"] = true, ["and"] = true, ["as"] = true,
  ["at"] = true, ["but"] = true, ["by"] = true, ["for"] = true,
  ["if"] = true, ["in"] = true, ["nor"] = true, ["of"] = true,
  ["on"] = true, ["or"] = true, ["per"] = true, ["so"] = true,
  ["the"] = true, ["to"] = true, ["up"] = true, ["vs"] = true,
  ["via"] = true, ["yet"] = true, ["with"] = true, ["from"] = true,
  ["into"] = true, ["onto"] = true, ["than"] = true,
}

local function apply_title_case(text)
  local output = {}
  local position = 1
  local word_index = 0

  while position <= #text do
    local space = text:find(" ", position, true)
    local word = space and text:sub(position, space - 1) or text:sub(position)
    local transformed = word

    if word ~= "" then
      word_index = word_index + 1
      local leading, core = word:match("^(.-)([%a].*)$")
      if core then
        local lowered = core:lower()
        local new_core
        if word_index > 1 and LOWERCASE_WORDS[lowered] then
          new_core = lowered
        else
          new_core = core:sub(1, 1):upper() .. core:sub(2)
        end
        transformed = leading .. new_core
      end
    end

    output[#output + 1] = transformed
    if not space then
      break
    end
    output[#output + 1] = " "
    position = space + 1
  end

  return table.concat(output)
end

local function transform(el)
  local text = pandoc.utils.stringify(el)
  local converted = apply_title_case(text)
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
