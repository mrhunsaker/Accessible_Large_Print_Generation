package.path = (os.getenv("LP_GUI_LUA_PATH") or "") .. ";" .. package.path

local action = assert(os.getenv("LP_GUI_ACTION"), "LP_GUI_ACTION is required")
local input_path = assert(os.getenv("LP_GUI_INPUT"), "LP_GUI_INPUT is required")
local output_path = assert(os.getenv("LP_GUI_OUTPUT"), "LP_GUI_OUTPUT is required")
local param = os.getenv("LP_GUI_PARAM") or ""
local param2 = os.getenv("LP_GUI_PARAM2") or ""
local translation = os.getenv("LP_TRANSLATION") or "UEB"

local function read_file(path)
  local file = assert(io.open(path, "r"))
  local text = file:read("*a")
  file:close()
  return text
end

local function write_file(path, text)
  local file = assert(io.open(path, "w"))
  file:write(text or "")
  file:close()
end

local function split_lines(text)
  local lines = {}
  for line in (text .. "\n"):gmatch("(.-)\n") do
    lines[#lines + 1] = line
  end
  return lines
end

local handlers = {}

handlers.dn_xml_tags = function(text)
  return require("dn_tools").add_pg_tags_to_xml(text)
end

handlers.dn_text_cleanup = function(text)
  return require("dn_tools").fix_text_file_paragraphs(text)
end

handlers.dx_dash = function()
  return require("dx_formatting_tools").insert_dash(param)
end

handlers.dx_prime = function()
  return require("dx_formatting_tools").insert_prime(param)
end

handlers.dx_fraction = function()
  return require("dx_formatting_tools").insert_fraction(param, param2)
end

handlers.dx_encode_fractions = function(text)
  return require("dx_formatting_tools").encode_fractions_in_selection(text)
end

handlers.lp_manual_tag = function(text)
  return require("lp_reference_pages").manual_tag_page_number(text)
end

handlers.dx_manual_tag = function(text)
  return require("dx_reference_pages").manual_tag_page_number(text, translation)
end

handlers.validate_pages = function(text)
  local entries = require("lp_reference_pages").validate_tagged_page_numbers(split_lines(text))
  local output = {}
  for _, entry in ipairs(entries) do
    output[#output + 1] = table.concat({
      entry.index,
      entry.value,
      entry.kind or "unknown",
      tostring(entry.in_order),
    }, "\t")
  end
  return table.concat(output, "\n")
end

handlers.lp_horizontal_list = function(text)
  local mode = param ~= "" and param or "auto"
  local lines = require("lp_formatting_tools").horizontal_list_to_vertical(text, mode, true)
  if not lines then
    return text
  end
  return table.concat(lines, "\n")
end

handlers.lp_math = function(text)
  return require("lp_formatting_tools").compress_linear_math(text)
end

handlers.lp_fill_in = function()
  return require("lp_formatting_tools").type_fill_in_line(param)
end

handlers.lp_exercise = function(text)
  local result = require("lp_formatting_tools").format_exercise_levels(split_lines(text))
  local output = {
    "questions\t" .. result.questions,
    "answers\t" .. result.answers,
  }
  for _, paragraph in ipairs(result.paragraphs) do
    output[#output + 1] = paragraph.style .. "\t" .. paragraph.text
  end
  return table.concat(output, "\n")
end

local handler = handlers[action]
if not handler then
  error("Unknown utility action: " .. action)
end

write_file(output_path, handler(read_file(input_path)))

function Pandoc(doc)
  return doc
end
