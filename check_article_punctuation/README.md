# Check Article Punctuation

Finds Greek article forms immediately followed by punctuation or another
non-whitespace character in Brenton's Septuagint. Results are candidates for
manual review; the script does not suggest or apply corrections.

## Usage

```bash
cd check_article_punctuation
python3 check_article_punctuation.py
```

The default paths are relative to the script, so it can also be run from the
project root:

```bash
python3 check_article_punctuation/check_article_punctuation.py
```

| Option | Default | Description |
|--------|---------|-------------|
| `--input` | Project `input/Brenton.tex` | Source LaTeX file |
| `--output` | Script `output/article_punctuation.tsv` | TSV destination; parent directories are created automatically |

Explicit relative paths are resolved from the current working directory.
Only the Python standard library and the project's shared utilities are needed.

## Detection

- Matches singular, plural, and dual article forms, including acute/grave and
  capitalized variants, with Unicode normalization.
- Preserves breathing marks and iota subscripts when comparing forms.
- Matches complete Greek words, rather than article-shaped parts of longer words.
- Includes accented `ὅ`, `ἥ`, `οἵ`, and `αἵ` only when the following word is
  enclitic `τε`, separated by punctuation and optional whitespace. Other uses of
  these ambiguous forms, including relative `ὅ, τι`, are excluded.
- Ignores spaces, tabs, line breaks, and TeX delimiters. Reconstructs decorative
  initial words (`\lettrine`) before checking their punctuation.
- Retains every candidate in the source, including occurrences already listed
  in `word_corrections.tsv`, so the report can be reviewed in full.

This is a spelling-based check, not grammatical parsing. For example, `ἡ·` may
be a damaged relative pronoun, and punctuation after an article may introduce an
intervening clause. It does not detect articles merged with a following Greek
word, or punctuation separated from the article by whitespace.

## Output

The script writes `output/article_punctuation.tsv`, with one row per occurrence
in source order, and prints a count grouped by the following character.

| Column | Description |
|--------|-------------|
| Line Number | Line number in the source file |
| Verse Reference | Reference supplied by the shared Brenton parser |
| Observed | Article with its immediately following character, e.g., `τὴν.` |
| Word | Article form as it appears in the normalized source |
| Following Word | Next Greek word on the same source line, if present |
| Character Name | Unicode name of the attached character, distinguishing similar-looking marks |
| Context | Short excerpt around the occurrence |
| Full Line | Complete normalized source line, including TeX, for detailed review |

Example candidates include `τὴν. διαθήκην` (Genesis 17:9), `ἐν τῷ· αὐγάζοντι`
(Leviticus 13:26), and `τοῖς, ἀμνοῖς` (Ezekiel 46:11).
