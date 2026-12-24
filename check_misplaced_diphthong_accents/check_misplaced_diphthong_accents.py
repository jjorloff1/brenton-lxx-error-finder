#!/usr/bin/env python3
"""Find Greek words with a diacritic on the first letter of a diphthong."""

import argparse
import csv
import sys
import unicodedata
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR.parent))

from shared.brenton_parser import BrentonParser


# Standard Greek diphthongs, represented as their base letters.
DIPHTHONGS = {
    ('α', 'ι'), ('ε', 'ι'), ('ο', 'ι'), ('υ', 'ι'),
    ('α', 'υ'), ('ε', 'υ'), ('η', 'υ'), ('ο', 'υ'),
}

# Valid words that match the general pattern but should not be reported.
EXCEPTION_WORDS = [
    'Κάϊν',
    'ἰσχύϊ',
    'Εὐιλάτ',
    'Ἀϊὲ',
    'ἐλάϊνον',
    'Εὐὶν',
    'Εὐὶ',
    'Ἁϊᾶ',
    'ὀσφύϊ',
    'Ἀῒν',
    'Ἀϊὰ',
    'Εὐιαλμαρωδὲκ',
    'Εὐιλὰ',
    'Ἀῒθ',
    'Ἀῒμ',
    'Ἀϊὼν',
    'Ἀϊλὼν',
    'Ἀῒ',
    'Ἀΐα',
    'Ἰουδάϊζον',
    'Ἰσχύϊ',
    'πρᾳΰτητος',
    'εὐίλατος',
    'εὐιλατεύοντα',
    'Ἀλληλούϊα',
    'Πρᾳΰθυμος',
    'καταπρᾳΰνει',
    'πρᾳΰθυμος',
    'πρᾳΰνει',
    "Λάϊσα",
    'πρᾳῢς',
    'πρᾳῢν',
    'εὐιλάτου',
    'Ἀϊδίας',
    'ἀλληλούϊα',
    'εὐιλατεύεις',
    'ἀϊδίου',
    'πρᾳΰτητι',
    'Κόϊντος',
    'κατεπρᾴυνεν'
]


def find_misplaced_diphthong_diacritic(word):
    """Return the first diphthong whose first letter has a combining mark.

    NFD makes this work for both precomposed polytonic Greek and text where
    the base letters and diacritics are already stored separately.
    """
    nfd = unicodedata.normalize('NFD', word)
    letters = []
    for char in nfd:
        if unicodedata.category(char).startswith('M'):
            if letters:
                letters[-1]['marks'].append(char)
        else:
            letters.append({'char': char, 'marks': []})

    for first, second in zip(letters, letters[1:]):
        pair = (first['char'].lower(), second['char'].lower())
        if pair in DIPHTHONGS and first['marks']:
            return pair
    return None


def process_brenton_file(brenton_path):
    """Return matching words with their Brenton line and verse context."""
    errors = []
    for ctx in BrentonParser(str(brenton_path)).parse():
        if not ctx.has_complete_ref:
            continue
        for word in ctx.greek_words:
            if word in EXCEPTION_WORDS:
                continue
            diphthong = find_misplaced_diphthong_diacritic(word)
            if diphthong:
                errors.append({
                    'line_num': ctx.line_num,
                    'verse_ref': ctx.verse_ref,
                    'word': word,
                    'full_line': ctx.line,
                })
    return errors


def write_errors_tsv(errors, output_path):
    """Write matching words to a tab-separated report."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w', encoding='utf-8', newline='') as output:
        writer = csv.writer(output, delimiter='\t')
        writer.writerow(['Line Number', 'Verse Reference', 'Word', 'Full Line'])
        for error in errors:
            writer.writerow([
                error['line_num'], error['verse_ref'], error['word'], error['full_line']
            ])


def main():
    parser = argparse.ArgumentParser(
        description='Find diacritics on the first letter of Greek diphthongs.'
    )
    parser.add_argument(
        '--input', type=Path,
        default=SCRIPT_DIR.parent / 'input' / 'Brenton-corrected.tex',
        help='Input .tex file (default: project input/Brenton-corrected.tex)',
    )
    parser.add_argument(
        '--output', type=Path,
        default=SCRIPT_DIR / 'output' / 'misplaced_diphthong_accents.tsv',
        help='Output TSV (default: script output/misplaced_diphthong_accents.tsv)',
    )
    args = parser.parse_args()

    errors = process_brenton_file(args.input)
    write_errors_tsv(errors, args.output)
    print(f'Found {len(errors)} words with a diacritic on the first letter of a diphthong.')
    print(f'Results saved to: {args.output}')


if __name__ == '__main__':
    main()
