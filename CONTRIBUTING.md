# Contributing

Thanks for looking at this project. It is a small tool with a narrow
job: audit forecast accuracy and keep every denominator visible.

## Good contributions

- A real forecast reporting trap the audit should flag, with a small
  synthetic example that shows it.
- A correction to a formula or definition, with a worked example.
- Clearer wording in the report or documentation.
- Tests for edge cases, such as zero demand, negative values or a
  single period.

## Ground rules

- Synthetic data only in examples and tests. Do not submit employer,
  client or customer data.
- No third party dependencies. The tool should keep running on a
  plain Python 3.9 or later install.
- Keep percentages honest. If a denominator is missing or periods
  were excluded, the report must say so.
- Run the tests before opening a pull request:

  ```bash
  python -m unittest discover -s tests -v
  ```

## Reporting a problem

Open an issue with the smallest synthetic CSV that shows the problem,
the command you ran, and what you expected the report to say.
