package.path = "pandoc/lua/?.lua;../lua/?.lua;" .. package.path

local lp_pages = require("lp_reference_pages")
local lp_format = require("lp_formatting_tools")
local dx_format = require("dx_formatting_tools")
local dx_pages = require("dx_reference_pages")
local dn = require("dn_tools")

local function assert_equal(actual, expected, label)
  if actual ~= expected then
    error(label .. ": expected " .. tostring(expected) .. ", got " .. tostring(actual))
  end
end

local tagged, count = lp_pages.auto_tag_page_numbers({ "Chapter One", "12", "A13", "16-18", "XIV" })
assert_equal(count, 4, "automatic page tag count")
assert_equal(tagged[2], "$pg12", "Arabic page tag")
assert_equal(tagged[3], "$pgA13", "lettered page tag")
assert_equal(tagged[4], "$pg16-18", "range page tag")
assert_equal(lp_pages.manual_tag_page_number("Chapter One"), "$pgChapter One", "manual page tag")
assert_equal(lp_pages.format_tagged_page_number("$pg12"), "12", "page tag formatting")
assert_equal(#lp_pages.validate_tagged_page_numbers(tagged), 4, "page validation count")

assert_equal(dx_format.insert_dash("em_dash"), "—", "dash insertion")
assert_equal(dx_format.insert_prime("single"), "′", "prime insertion")
assert_equal(dx_format.insert_fraction(1, 2), "½", "compact fraction")
assert_equal(dx_format.insert_fraction(132, 65), "[[*fs*]]132[[*fl*]]65[[*fe*]]", "coded fraction")
assert_equal(dx_format.encode_fractions_in_selection("132.65/567.9"), "[[*fs*]]132.65[[*fl*]]567.9[[*fe*]]", "fraction encoding")
local dx_tagged, dx_count = dx_pages.auto_tag_page_numbers({ "13-15", "c", "xiv", "12" }, "UEB")
assert_equal(dx_count, 4, "DX page tag count")
assert_equal(dx_tagged[1], "$pg13-15[[*lec*]]15", "DBT continuation tag")
assert_equal(dx_tagged[2], "$pgc[[*ii*]]", "UEB letter-sign tag")
assert_equal(dx_pages.manual_tag_page_number("xiv", "EBAE"), "$pgxiv[[*ii*]]", "EBAE manual tag")

local vertical = lp_format.horizontal_list_to_vertical("a. one b. two c. three", "ordered", true)
assert_equal(#vertical, 3, "horizontal list conversion")
assert_equal(vertical[1], "a. one", "horizontal list first item")
assert_equal(lp_format.type_fill_in_line(8), " ________", "fill-in line")
assert_equal(lp_format.substitute_fill_ins("answer _"), "answer ________", "exercise fill-in")

local xml = dn.add_pg_tags_to_xml('<pagenum id="p12">12</pagenum><pagenum value="A13"/>')
assert_equal(xml, '<pagenum id="p12">$pg12</pagenum><pagenum value="$pgA13"/>', "XML page tags")
assert_equal(dn.fix_text_file_paragraphs("first line\nsecond line\n\nnext paragraph"), "first line second line\n\nnext paragraph", "text paragraph cleanup")

function Pandoc(doc)
  return doc
end
