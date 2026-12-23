# About this build

This documentation was built on **2026-12-23 12:05 UTC** from commit cb2df38 on branch main, for **scribed 0.0.32** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.32) is behind the latest release on PyPI (0.0.33): `pip install scribed` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | cb2df382d557984bc8f6c3c19c4c18333ad922a9 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scribed    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scribed                                                            |
| Run          | 51327667736                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | cb2df382d557984bc8f6c3c19c4c18333ad922a9 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.26  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #00648f                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.33, newer than the documented version (0.0.32).

## Reproduce

```bash
git clone https://github.com/thorwhalen/scribed && cd scribed
git checkout cb2df382d557984bc8f6c3c19c4c18333ad922a9
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
