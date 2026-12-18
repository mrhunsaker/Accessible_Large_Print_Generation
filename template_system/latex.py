from __future__ import annotations

from pathlib import Path

from template_system.theme import Theme

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"
BASE_STY = TEMPLATE_DIR / "latex" / "base.sty"
BASE_TEX = TEMPLATE_DIR / "latex" / "base.tex"


def _replace(template: str, theme: Theme) -> str:
    line_height = int(theme.base_font_pt * 1.2 + 0.5)
    values = {
        "BASE_FONT": str(theme.base_font_pt),
        "LINE_HEIGHT": str(line_height),
        "HEADING1": str(theme.font_size("heading1")),
        "HEADING1_LINE": str(int(theme.font_size("heading1") * 1.2 + 0.5)),
        "HEADING2": str(theme.font_size("heading2")),
        "HEADING2_LINE": str(int(theme.font_size("heading2") * 1.2 + 0.5)),
        "HEADING3": str(theme.font_size("heading3")),
        "HEADING3_LINE": str(int(theme.font_size("heading3") * 1.2 + 0.5)),
        "FONT": theme.font_family,
        "PAGE_WIDTH": str(theme.page_width_in),
        "PAGE_HEIGHT": str(theme.page_height_in),
        "MARGIN": str(theme.margin_in),
        "PINK": theme.colors["reference_pink"].lstrip("#"),
        "YELLOW": theme.colors["caption_yellow"].lstrip("#"),
        "STRIPE": theme.colors["table_stripe"].lstrip("#"),
        "TEXT": theme.colors["text"].lstrip("#"),
    }
    for key, value in values.items():
        template = template.replace("@@" + key + "@@", value)
    return template


STY_TEMPLATE = r"""\NeedsTeXFormat{LaTeX2e}
\ProvidesPackage{large-print}
\RequirePackage{fontspec}
\RequirePackage{xcolor}
\RequirePackage{geometry}
\RequirePackage{fancyhdr}
\RequirePackage{titlesec}
\RequirePackage{longtable,booktabs,array}
\RequirePackage{tabularx}
\RequirePackage{colortbl}
\RequirePackage{graphicx}
\RequirePackage{calc}
\RequirePackage{etoolbox}
\RequirePackage{caption}
\RequirePackage{soul}
\RequirePackage{hyperref}
\geometry{paperwidth=@@PAGE_WIDTH@@in,paperheight=@@PAGE_HEIGHT@@in,margin=@@MARGIN@@in}
\definecolor{referencepink}{HTML}{@@PINK@@}
\definecolor{captionyellow}{HTML}{@@YELLOW@@}
\definecolor{tablestripe}{HTML}{@@STRIPE@@}
\definecolor{lptext}{HTML}{@@TEXT@@}
\newcounter{none}
\newcommand{\LPBaseFontSize}{@@BASE_FONT@@}
\AtBeginDocument{\color{lptext}\fontsize{@@BASE_FONT@@pt}{@@LINE_HEIGHT@@pt}\selectfont}
\IfFontExistsTF{@@FONT@@}{\setmainfont{@@FONT@@}}{\IfFontExistsTF{DejaVu Sans}{\setmainfont{DejaVu Sans}}{\setmainfont{Latin Modern Roman}}}
\titleformat{\chapter}[block]{\fontsize{@@HEADING1@@pt}{@@HEADING1_LINE@@pt}\selectfont\bfseries}{\thechapter}{0.5em}{}
\titleformat{\section}[block]{\fontsize{@@HEADING2@@pt}{@@HEADING2_LINE@@pt}\selectfont\bfseries}{\thesection}{0.5em}{}
\titleformat{\subsection}[block]{\fontsize{@@HEADING3@@pt}{@@HEADING3_LINE@@pt}\selectfont\bfseries}{\thesubsection}{0.5em}{}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.12in}
\setlength{\emergencystretch}{3em}
\fancyhf{}
\fancyhead[L]{\leftmark}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{0pt}
\renewcommand{\footrulewidth}{0pt}
\renewcommand{\chaptermark}[1]{\markboth{#1}{#1}}
\renewcommand{\sectionmark}[1]{}
\renewcommand{\subsectionmark}[1]{}
\fancypagestyle{plain}{%
  \fancyhf{}%
  \fancyhead[L]{\leftmark}%
  \fancyfoot[C]{\thepage}%
  \renewcommand{\headrulewidth}{0pt}%
  \renewcommand{\footrulewidth}{0pt}%
}
\pagestyle{fancy}
\makeatletter
\newsavebox\lp@pandoc@box
\providecommand*\pandocbounded[1]{%
  \sbox\lp@pandoc@box{#1}%
  \Gscale@div\@tempa{\textheight}{\dimexpr\ht\lp@pandoc@box+\dp\lp@pandoc@box\relax}%
  \Gscale@div\@tempb{\linewidth}{\wd\lp@pandoc@box}%
  \ifdim\@tempb\p@<\@tempa\p@\let\@tempa\@tempb\fi
  \ifdim\@tempa\p@<\p@\scalebox{\@tempa}{\usebox\lp@pandoc@box}%
  \else\usebox{\lp@pandoc@box}%
  \fi
}
\makeatother
\providecommand{\tightlist}{%
  \setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\newcommand{\PrintReferencePage}[1]{%
  \par\noindent
  \fcolorbox{referencepink}{referencepink}{%
    \parbox{\dimexpr\linewidth-2\fboxsep-2\fboxrule\relax}{#1\hfill#1}%
  }\par}
\DeclareCaptionFormat{yellow}{%
  \colorbox{captionyellow}{%
    \parbox{\dimexpr\linewidth-2\fboxsep\relax}{#1#2#3}%
  }%
}
\captionsetup[figure]{format=yellow}
\AtBeginEnvironment{longtable}{%
  \rowcolors{2}{tablestripe}{white}%
  \setlength{\LTleft}{0pt}%
  \setlength{\LTright}{0pt}%
}
\AtBeginEnvironment{tabular}{\rowcolors{2}{tablestripe}{white}}
\AtBeginEnvironment{tabularx}{\rowcolors{2}{tablestripe}{white}}
\hypersetup{hidelinks}
\urlstyle{same}
"""

TEX_TEMPLATE = r"""\documentclass[12pt]{report}
\usepackage{unicode-math}
\usepackage{large-print}
$if(title)$\title{$title$}$endif$
$for(author)$\author{$author$}$endfor$
$if(date)$\date{$date$}$endif$
$for(header-includes)$
$header-includes$
$endfor$
\setcounter{secnumdepth}{2}
\setcounter{tocdepth}{2}
\begin{document}
$if(title)$\maketitle$endif$
$for(include-before)$
$include-before$
$endfor$
$if(toc)$\tableofcontents$endif$
$body$
$for(include-after)$
$include-after$
$endfor$
\end{document}
"""


def generate_latex(theme: Theme, style_destination: Path, template_destination: Path) -> tuple[Path, Path]:
    style_destination.parent.mkdir(parents=True, exist_ok=True)
    template_destination.parent.mkdir(parents=True, exist_ok=True)
    style_source = BASE_STY.read_text(encoding="utf-8") if BASE_STY.is_file() else STY_TEMPLATE
    template_source = BASE_TEX.read_text(encoding="utf-8") if BASE_TEX.is_file() else TEX_TEMPLATE
    style_destination.write_text(_replace(style_source, theme), encoding="utf-8")
    template_destination.write_text(_replace(template_source, theme), encoding="utf-8")
    return style_destination, template_destination
