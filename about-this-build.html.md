# About this build

This documentation was built on **2026-12-21 02:18 UTC** from commit 7f5fa06 on branch main, for **falaw 0.0.114** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.114) is behind the latest release on PyPI (0.0.115): `pip install falaw` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 7f5fa061276bb99792d2fe303e72407e2d99b100 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/falaw        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/falaw                                                                |
| Run          | 50713176941                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 7f5fa061276bb99792d2fe303e72407e2d99b100 (in the history of the built commit) |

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
| theme         | auto (Sphinx theme pydata_sphinx_theme) |
| accent        | #804a00                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.0.115, newer than the documented version (0.0.114).

## Reproduce

```bash
git clone https://github.com/reeleehq/falaw && cd falaw
git checkout 7f5fa061276bb99792d2fe303e72407e2d99b100
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
