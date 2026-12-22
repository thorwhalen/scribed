# About this build

This documentation was built on **2026-12-22 19:19 UTC** from commit 0ecdada on branch main, for **scribed 0.0.28** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.28) is behind the latest release on PyPI (0.0.29): `pip install scribed` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 0ecdada103e6aef5e3e576c365ac2e78328eb4d4 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/thorwhalen/scribed    |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | thorwhalen/scribed                                                            |
| Run          | 51147034124                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 0ecdada103e6aef5e3e576c365ac2e78328eb4d4 (in the history of the built commit) |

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

Latest release: 0.0.29, newer than the documented version (0.0.28).

## Reproduce

```bash
git clone https://github.com/thorwhalen/scribed && cd scribed
git checkout 0ecdada103e6aef5e3e576c365ac2e78328eb4d4
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
