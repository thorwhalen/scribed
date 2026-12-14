# About this build

This documentation was built on **2026-12-14 19:04 UTC** from commit 2e7364f on branch main, for **scribed 0.0.24** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.24) is behind the latest release on PyPI (0.0.25): `pip install scribed` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 2e7364f4b95432385ae301d58513cd9510412387 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scribed    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scribed                                                            |
| Run          | 49367654063                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 2e7364f4b95432385ae301d58513cd9510412387 (in the history of the built commit) |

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

Latest release: 0.0.25, newer than the documented version (0.0.24).

## Reproduce

```bash
git clone https://github.com/thorwhalen/scribed && cd scribed
git checkout 2e7364f4b95432385ae301d58513cd9510412387
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
