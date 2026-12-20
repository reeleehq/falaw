# About this build

This documentation was built on **2026-12-20 16:13 UTC** from commit 4f99785 on branch main, for **falaw 0.0.113** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.0.113) is behind the latest release on PyPI (0.0.114): `pip install falaw` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 4f99785be3523790d62086dd139f0f8b63994de3 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/falaw        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/falaw                                                                |
| Run          | 50648556319                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 4f99785be3523790d62086dd139f0f8b63994de3 (in the history of the built commit) |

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

Latest release: 0.0.114, newer than the documented version (0.0.113).

## Reproduce

```bash
git clone https://github.com/reeleehq/falaw && cd falaw
git checkout 4f99785be3523790d62086dd139f0f8b63994de3
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
