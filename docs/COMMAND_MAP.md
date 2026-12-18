# Command map: original commands to Pandoc/Lua

The uploaded ribbon inventory contained 45 unique commands (17 `Dx_*`, 17
`Lp_*`, one `LP_*`, five `Sh_*`, three `MS_*`, and two `DN_*`). This map records
where each reusable behavior lives now. The Python/UNO implementation has been
removed; “not representable” means the operation depends on a live word-
processor document or interactive UI rather than on Pandoc's AST.

The upstream [`jerrywhittaker/vistatype-lp`](https://github.com/jerrywhittaker/vistatype-lp)
repository at commit `63e142d9` is a newer, full-source behavioral reference
with 44 ribbon callbacks. It is not the same inventory as the uploaded files.
See `implementation_plan.json` for both `command_map` and `upstream_command_map`,
plus the upstream GPL/license-provenance review item.

## Shared commands

| Original command | Current location or disposition |
|---|---|
| `Sh_Apply_Title_Case_Capitalization` | `pandoc/filters/sh-apply-title-case.lua` |
| `Sh_Doc_Info` | Not representable: page-style and cursor information requires a live document. |
| `Sh_Keep_Lines_Of_Para_Together` | Not representable as a generic Pandoc style property. |
| `Sh_Move_Paragraph_To_Next_Page` | Not representable as a portable page-break toggle. |
| `Sh_Show_Char_Val` | Not representable: there is no cursor in a batch AST. |

## Configuration commands

| Original command | Current location or disposition |
|---|---|
| `MS_Change_Word_Configuration_to_New_Install` | Not representable: application view and AutoCorrect settings are outside Pandoc. |
| `MS_Change_Word_Configuration_to_Large_Print` | Use the reference document for document styles; application settings remain external. |
| `MS_Change_Word_Configuration_to_Braille` | Not representable as an application-wide setting. |

## Large-print commands

| Original command | Current location or disposition |
|---|---|
| `LP_Attach_LP_Template` | Use `--reference-doc=reference-doc/LargePrintTemplate-reference.odt`. |
| `Lp_AutoTag_Page_Numbers` | `lp-tag-reference-page-numbers.lua`; string helper in `pandoc/lua/lp_reference_pages.lua`. |
| `Lp_Manual_Tag_with_Dollar_pg` | `lp_reference_pages.manual_tag_page_number` for a caller-selected string. |
| `Lp_Format_Page_Numbers` | `lp-format-tagged-page-numbers.lua`. |
| `Lp_Validate_Dollar_PG` | `lp_reference_pages.validate_tagged_page_numbers` returns structured entries. |
| `Lp_File_Fix_Sequence` | `lp-fix-common-file-errors.lua` plus `lp-delete-multiple-paragraph-marks.lua`. |
| `Lp_Selected_File_CleanUp` | Use the whole-document filters; Pandoc has no selection scope. |
| `Lp_Horz_List_To_Vertical` | `lp-horizontal-list-to-vertical.lua` for safe ordered detection; explicit string modes are in `lp_formatting_tools.lua`. |
| `Lp_Compress_Linear_Math` | `lp-compress-linear-math.lua` and `lp_formatting_tools.compress_linear_math`. |
| `Lp_Toggle_Space_After_Current_Para` | Not representable as a portable paragraph property. |
| `Lp_Keep_With_Next_Para` | Not representable as a portable paragraph property. |
| `Lp_Type_Fill_In_Line` | Fixed-length text generation is in `lp_formatting_tools.type_fill_in_line`; cursor insertion and right-margin tab stops are not AST operations. |
| `Lp_Format_Exercise_Lv_1_and_Lv_2` | `lp-format-exercise-levels.lua` and `lp_formatting_tools.format_exercise_levels`. |
| Picture, table, About, and video commands | Not implemented by the Pandoc pipeline. |

## Braille/BANA commands

| Original command | Current location or disposition |
|---|---|
| `Dx_AutoTag_Page_Numbers` | `dx-tag-reference-page-numbers.lua`; set `LP_TRANSLATION` for UEB or EBAE. |
| `Dx_Manual_Tag_with_Dollar_pg` | `dx_reference_pages.manual_tag_page_number` for a caller-selected string. |
| `Dx_Format_Tagged_Page_Numbers` | `dx-format-tagged-page-numbers.lua`. |
| `Dx_Ref_Pg_Number_Sequence_Menu` | Use `lp_reference_pages.validate_tagged_page_numbers` for the shared validation data. |
| `Dx_File_Fix_Sequence` | `dx-fix-common-file-errors.lua` plus the paragraph-mark filter; set `LP_TRANSLATION` to UEB or EBAE. |
| `Dx_Selected_File_CleanUp` | Use whole-document filters; there is no selection scope. |
| `Dx_Compress_Linear_Math` | `dx-compress-linear-math.lua`. |
| `Dx_Horz_List_To_Vertical` | `lp-horizontal-list-to-vertical.lua` or `lp_formatting_tools.horizontal_list_to_vertical`. |
| `Dx_Type_Dashes` | `dx_formatting_tools.insert_dash`, `insert_prime`, and `insert_fraction` return text for a caller to insert. |
| `Dx_Spelling_List` | `dx-format-spelling-list.lua`; it duplicates text but does not invent an uncontracted-braille code. |
| Remaining Dx commands | Not implemented where they require unavailable BANA styles or live-document behavior. |

## DAISY/NIMAS and text commands

| Original command | Current location |
|---|---|
| `DN_Add_PgNo_Tags_To_DAISY_or_NIMAS` | `pandoc/lua/dn_tools.lua` → `add_pg_tags_to_xml`. |
| `DN_Remove_Para_Formatting_From_Text_Files` | `pandoc/lua/dn_tools.lua` → `fix_text_file_paragraphs`. |

## GUI integration

The [Large Print Studio guide](GUI.md) maps the current filters to an
accessible NiceGUI interface. GUI options are validated by `gui/core.py` and
are passed to filters only through explicit, allowlisted settings. Operations that
require a live document remain outside the GUI pipeline.

## AST limitations

Drop caps, text frames, inline image confirmation, live paragraph properties,
cursor selection, dialogs, and application configuration cannot be faithfully
recreated by a Pandoc Lua filter. They are intentionally not represented by
stub functions. The reference document handles style and page setup; all
other source-specific structures need separate review.
