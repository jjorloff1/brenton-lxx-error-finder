# Check Misplaced Diphthong Diacritics

Finds Greek words with a diacritic on the first letter of a diphthong in Brenton's Septuagint text. Results are review candidates; the script does not make corrections.

## What It Checks

The script recognizes these diphthongs: αι, ει, οι, υι, αυ, ευ, ηυ, and ου. It flags a word when the first letter of one of these pairs has any Unicode combining diacritic, including accents, breathing marks, and diaeresis.

Valid words that match this pattern can be added to `EXCEPTION_WORDS` in the script. Exact word matches in that list are skipped. The current list includes `Κάϊν` and `ἰσχύϊ`.

## Usage

From the project root:

```bash
python3 check_misplaced_diphthong_accents/check_misplaced_diphthong_accents.py
```

The default input is `input/Brenton-corrected.tex`. To specify a different input or output path:

```bash
python3 check_misplaced_diphthong_accents/check_misplaced_diphthong_accents.py \
  --input path/to/source.tex \
  --output check_misplaced_diphthong_accents/output/review.tsv
```

## Output

By default, the script writes `output/misplaced_diphthong_accents.tsv` in this folder. The tab-separated report has these columns:

- **Line Number**: Source line number
- **Verse Reference**: Brenton book, chapter, and verse
- **Word**: Word containing the match
- **Full Line**: Complete source line for context
