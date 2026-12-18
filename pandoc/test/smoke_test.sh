#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

FILTERS=../filters
TMPDIR_TEST=$(mktemp -d)
trap 'rm -rf "$TMPDIR_TEST"' EXIT

assert_contains() {
  local file=$1
  local expected=$2
  if ! grep -F -- "$expected" "$file" >/dev/null; then
    printf 'Expected %s to contain: %s\n' "$file" "$expected" >&2
    cat "$file" >&2
    exit 1
  fi
}

assert_not_contains() {
  local file=$1
  local unexpected=$2
  if grep -F -- "$unexpected" "$file" >/dev/null; then
    printf 'Expected %s not to contain: %s\n' "$file" "$unexpected" >&2
    cat "$file" >&2
    exit 1
  fi
}

pandoc fix-errors-sample.md -f markdown-smart -t plain \
  --lua-filter="$FILTERS/lp-fix-common-file-errors.lua" > "$TMPDIR_TEST/fix-errors.txt"
assert_contains "$TMPDIR_TEST/fix-errors.txt" "triple-dash"
assert_contains "$TMPDIR_TEST/fix-errors.txt" "double-dash"
assert_not_contains "$TMPDIR_TEST/fix-errors.txt" "   "
assert_contains "$TMPDIR_TEST/fix-errors.txt" "98.6′"
assert_contains "$TMPDIR_TEST/fix-errors.txt" "12″"

pandoc sample.md -t plain \
  --lua-filter="$FILTERS/lp-fix-common-file-errors.lua" \
  --lua-filter="$FILTERS/lp-delete-multiple-paragraph-marks.lua" \
  --lua-filter="$FILTERS/lp-horizontal-list-to-vertical.lua" > "$TMPDIR_TEST/sample.txt"
assert_contains "$TMPDIR_TEST/sample.txt" "a. the Sparrow"
assert_contains "$TMPDIR_TEST/sample.txt" "d. the Beetle"

cat > "$TMPDIR_TEST/pages.md" <<'EOF'
12

A13

16-18

XIV

Chapter One
EOF
pandoc "$TMPDIR_TEST/pages.md" -t plain \
  --lua-filter="$FILTERS/lp-tag-reference-page-numbers.lua" > "$TMPDIR_TEST/tagged.txt"
assert_contains "$TMPDIR_TEST/tagged.txt" '$pg12'
assert_contains "$TMPDIR_TEST/tagged.txt" '$pgA13'
assert_contains "$TMPDIR_TEST/tagged.txt" '$pg16-18'
assert_contains "$TMPDIR_TEST/tagged.txt" '$pgXIV'
pandoc "$TMPDIR_TEST/pages.md" -t plain \
  --lua-filter="$FILTERS/lp-tag-reference-page-numbers.lua" \
  --lua-filter="$FILTERS/lp-format-tagged-page-numbers.lua" > "$TMPDIR_TEST/formatted.txt"
assert_not_contains "$TMPDIR_TEST/formatted.txt" '$pg'
assert_contains "$TMPDIR_TEST/formatted.txt" "Chapter One"

printf 'the quick brown fox and the lazy dog\n' > "$TMPDIR_TEST/title.md"
pandoc "$TMPDIR_TEST/title.md" -t plain \
  --lua-filter="$FILTERS/sh-apply-title-case.lua" > "$TMPDIR_TEST/title.txt"
assert_contains "$TMPDIR_TEST/title.txt" "The Quick Brown Fox and the Lazy Dog"

printf 'y = 2 x + 1\n' > "$TMPDIR_TEST/math.md"
pandoc "$TMPDIR_TEST/math.md" -t plain \
  --lua-filter="$FILTERS/lp-compress-linear-math.lua" > "$TMPDIR_TEST/lp-math.txt"
assert_contains "$TMPDIR_TEST/lp-math.txt" "2x+1"
pandoc "$TMPDIR_TEST/math.md" -t plain \
  --lua-filter="$FILTERS/dx-compress-linear-math.lua" > "$TMPDIR_TEST/dx-math.txt"
assert_contains "$TMPDIR_TEST/dx-math.txt" "y = 2x+1"

printf 'word --- surrounded by dashes\n' > "$TMPDIR_TEST/dx-cleanup.md"
pandoc "$TMPDIR_TEST/dx-cleanup.md" -f markdown-smart -t plain \
  --lua-filter="$FILTERS/dx-fix-common-file-errors.lua" > "$TMPDIR_TEST/dx-ueb.txt"
assert_contains "$TMPDIR_TEST/dx-ueb.txt" "word - surrounded by dashes"
LP_TRANSLATION=EBAE pandoc "$TMPDIR_TEST/dx-cleanup.md" -f markdown-smart -t plain \
  --lua-filter="$FILTERS/dx-fix-common-file-errors.lua" > "$TMPDIR_TEST/dx-ebae-cleanup.txt"
assert_contains "$TMPDIR_TEST/dx-ebae-cleanup.txt" "word-surrounded by dashes"

printf 'The fraction 132.65/567.9 appears here.\n' > "$TMPDIR_TEST/fraction.md"
pandoc "$TMPDIR_TEST/fraction.md" -t plain \
  --lua-filter="$FILTERS/dx-encode-fractions.lua" > "$TMPDIR_TEST/fraction.txt"
assert_contains "$TMPDIR_TEST/fraction.txt" '[[*fs*]]132.65[[*fl*]]567.9[[*fe*]]'

printf 'cat\n' > "$TMPDIR_TEST/spelling.md"
pandoc "$TMPDIR_TEST/spelling.md" -t plain \
  --lua-filter="$FILTERS/dx-format-spelling-list.lua" > "$TMPDIR_TEST/spelling.txt"
assert_contains "$TMPDIR_TEST/spelling.txt" "cat  cat"

cat > "$TMPDIR_TEST/dx-pages.md" <<'EOF'
13-15

c

xiv

12
EOF
pandoc "$TMPDIR_TEST/dx-pages.md" -t plain \
  --lua-filter="$FILTERS/dx-tag-reference-page-numbers.lua" > "$TMPDIR_TEST/dx-tagged.txt"
assert_contains "$TMPDIR_TEST/dx-tagged.txt" '$pg13-15[[*lec*]]15'
assert_contains "$TMPDIR_TEST/dx-tagged.txt" '$pgc[[*ii*]]'
assert_contains "$TMPDIR_TEST/dx-tagged.txt" '$pgxiv'
LP_TRANSLATION=EBAE pandoc "$TMPDIR_TEST/dx-pages.md" -t plain \
  --lua-filter="$FILTERS/dx-tag-reference-page-numbers.lua" > "$TMPDIR_TEST/dx-ebae.txt"
assert_contains "$TMPDIR_TEST/dx-ebae.txt" '$pgxiv[[*ii*]]'

cat > "$TMPDIR_TEST/exercise.md" <<'EOF'
1 Who killed Cock Robin?

a. the Sparrow _
EOF
pandoc "$TMPDIR_TEST/exercise.md" -t plain \
  --lua-filter="$FILTERS/lp-format-exercise-levels.lua" > "$TMPDIR_TEST/exercise.txt"
assert_contains "$TMPDIR_TEST/exercise.txt" "1 Who killed Cock Robin?"
assert_contains "$TMPDIR_TEST/exercise.txt" "________"

pandoc sample.md -t plain --lua-filter=module_test.lua > /dev/null
printf 'Pandoc smoke tests passed.\n'
