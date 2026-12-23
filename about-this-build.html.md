# About this build

This documentation was built on **2026-12-23 08:06 UTC** from commit 721ce26 on branch main, for **falaw 0.0.119** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.119) is behind the latest release on PyPI (0.0.120): `pip install falaw` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 721ce26f9b1859fa2704d11cd2684415d4ac4c53 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/falaw        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/falaw                                                                |
| Run          | 51282417739                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 721ce26f9b1859fa2704d11cd2684415d4ac4c53 (in the history of the built commit) |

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

Latest release: 0.0.120, newer than the documented version (0.0.119).

## Reproduce

```bash
git clone https://github.com/reeleehq/falaw && cd falaw
git checkout 721ce26f9b1859fa2704d11cd2684415d4ac4c53
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
