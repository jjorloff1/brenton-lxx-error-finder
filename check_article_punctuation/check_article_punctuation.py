#!/usr/bin/env python3
"""Find article forms immediately followed by punctuation or other non-space characters.

Produces review candidates without suggesting or applying corrections. Some
matches may be legitimate punctuation or damaged forms of other Greek words.
"""

import argparse
import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

# Add parent directory to path to import shared modules.
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent))

from shared.brenton_parser import BrentonParser
from shared.greek_utils import normalize_text


# Singular, plural, and dual forms, including acute/grave variants. Preserve
# breathing marks and iota subscripts to distinguish articles from other words.
ARTICLE_FORMS = set(normalize_text(
    'ὁ ἡ τό τὸ τοῦ τῆς τῷ τῇ τόν τὸν τήν τὴν '
    'οἱ αἱ τά τὰ τῶν τοῖς ταῖς τούς τοὺς τάς τὰς τώ τὼ τοῖν'
).split())

# These accented forms overlap with relative pronouns. Include them only before
# enclitic τε; in particular, do not flag the relative-pronoun spelling ὅ, τι.
ACCENTED_ARTICLE_FORMS = set(normalize_text('ὅ ἥ οἵ αἵ').split())

# Enumerate letters rather than entire Greek Unicode blocks, which also contain
# punctuation. Combining marks stay attached to the word they belong to.
GREEK_LETTERS = ''.join(
    chr(code)
    for start, end in ((0x0370, 0x0400), (0x1F00, 0x2000))
    for code in range(start, end)
    if unicodedata.category(chr(code)) in ('Lu', 'Ll', 'Lt')
)
GREEK_WORD = re.compile(f'[{GREEK_LETTERS}][{GREEK_LETTERS}\u0300-\u036f]*')

# Reconstruct the opening word before scanning, so a decorative initial is not
# mistaken for a standalone article followed by a TeX brace.
LETTRINE_PATTERNS = (
    re.compile(r'\\lettrine(?:\[[^\]]*\])?\{\\textcolor\{[^}]+\}\{([^}]+)\}\}\{([^}]*)\}'),
    re.compile(r'\\lettrine(?:\[[^\]]*\])?\{([^{}]+)\}\{([^{}]*)\}'),
)


def prepare_line(line):
    """Normalize and remove verse markup while retaining text punctuation."""
    line = normalize_text(line)
    line = re.sub(r'(?<!\\)%.*', '', line)
    for pattern in LETTRINE_PATTERNS:
        line = pattern.sub(lambda match: match[1] + match[2], line)
    return re.sub(r'\\(?:vs|ch)\{[^}]*\}', ' ', line)


def find_article_punctuation(line):
    """Find candidates in a source line, ignoring whitespace and TeX delimiters."""
    text = prepare_line(line)
    words = list(GREEK_WORD.finditer(text))
    candidates = []

    for index, match in enumerate(words):
        word = match.group()
        lower_word = word.lower()
        if lower_word not in ARTICLE_FORMS and lower_word not in ACCENTED_ARTICLE_FORMS:
            continue
        # Do not match the Greek suffix of a mixed-script word.
        if match.start() and (text[match.start() - 1].isalnum()
                              or unicodedata.category(text[match.start() - 1]).startswith('M')):
            continue
        if match.end() == len(text):
            continue

        following_character = text[match.end()]
        if following_character.isspace() or following_character in '{}[]\\':
            continue

        following_match = words[index + 1] if index + 1 < len(words) else None
        following_word = following_match.group() if following_match else ''
        if lower_word in ACCENTED_ARTICLE_FORMS:
            if following_word.lower() != 'τε':
                continue
            # Require only punctuation/spacing between the article and τε.
            between = text[match.end():following_match.start()]
            if not all(char.isspace() or unicodedata.category(char).startswith('P')
                       for char in between):
                continue

        start = words[max(0, index - 3)].start()
        end = words[min(len(words) - 1, index + 4)].end()
        while end < len(text) and not text[end].isspace() and text[end] not in '{}[]\\':
            end += 1
        context = text[start:end]
        if start > words[0].start():
            context = '… ' + context
        if end < words[-1].end():
            context += ' …'

        candidates.append({
            'word': word,
            'following_character': following_character,
            'character_name': unicodedata.name(following_character, 'UNNAMED CHARACTER'),
            'following_word': following_word,
            'context': context,
        })

    return candidates


def process_brenton_file(brenton_path):
    """Attach source line numbers and verse references using the shared parser."""
    candidates = []
    for ctx in BrentonParser(brenton_path).parse():
        if not ctx.has_complete_ref or not ctx.greek_words:
            continue
        for candidate in find_article_punctuation(ctx.line):
            candidates.append({
                'line_num': ctx.line_num,
                'verse_ref': ctx.verse_ref,
                **candidate,
                'full_line': ctx.line,
            })
    return candidates


def write_candidates_tsv(candidates, output_path):
    """Write one row per occurrence, in source order, for manual review."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8', newline='') as output:
        writer = csv.writer(output, delimiter='\t')
        writer.writerow([
            'Line Number', 'Verse Reference', 'Observed', 'Word',
            'Following Word', 'Character Name', 'Context', 'Full Line',
        ])
        for candidate in candidates:
            writer.writerow([
                candidate['line_num'], candidate['verse_ref'],
                candidate['word'] + candidate['following_character'], candidate['word'],
                candidate['following_word'], candidate['character_name'],
                candidate['context'], candidate['full_line'],
            ])


def main():
    parser = argparse.ArgumentParser(
        description='Find punctuation immediately after Greek article forms for review.'
    )
    parser.add_argument('--input', type=Path,
                        default=SCRIPT_DIR.parent / 'input' / 'Brenton.tex',
                        help='Input .tex file (default: project input/Brenton.tex)')
    parser.add_argument('--output', type=Path,
                        default=SCRIPT_DIR / 'output' / 'article_punctuation.tsv',
                        help='Output TSV (default: script output/article_punctuation.tsv)')
    args = parser.parse_args()

    candidates = process_brenton_file(args.input)
    write_candidates_tsv(candidates, args.output)

    print('\nSummary:')
    print(f'  Total article punctuation candidates: {len(candidates)}')
    counts = Counter(candidate['following_character'] for candidate in candidates)
    for character, count in sorted(counts.items()):
        name = unicodedata.name(character, 'UNNAMED CHARACTER')
        print(f'    {character!r} ({name}): {count}')
    print(f'\nResults saved to: {args.output}')


if __name__ == '__main__':
    main()
