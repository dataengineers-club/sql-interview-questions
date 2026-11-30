# Editions and versions

The book and this repository are versioned together, so you can always find the code that matches the copy you are reading.

## Which version matches my book?

The copyright page of the book names the code version, for example:

> The code that matches this printing is tagged `v1.0-first-edition`.

Check out that tag to get exactly the files printed in your copy:

```bash
git clone https://github.com/dataengineers-club/sql-interview-questions
cd sql-interview-questions
git checkout v1.0-first-edition
```

The `main` branch always has the latest corrected version.

## Tag plan

| Tag | When | What changes |
| --- | --- | --- |
| `v1.0-first-edition` | Launch of the first edition | The code, data and tests printed in the first edition |
| `v1.1`, `v1.2`, ... | Errata releases | Fixes to solutions, tests, notes or cheat sheets that readers report. The data and the exercise numbering stay the same, so the book still matches. Each fix is listed in `CHANGELOG.md` with the exercise ID. |
| `v2.0-second-edition` | A new edition of the book | New or changed exercises, possibly new data. The first edition stays available under its own tag. |

## Reporting an error

Open an issue and include:

- the exercise ID (for example Q22),
- the version from your copyright page,
- what you expected and what you got.

Confirmed errors are fixed in the next `v1.x` release and listed in `CHANGELOG.md`.
