# About this build

This documentation was built on **2026-12-23 19:03 UTC** from commit fbe31ef on branch main, for **falaw 0.0.122** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | fbe31ef350e7963db07cce938a5d3afe0e066eb3 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/falaw        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/falaw                                                                |
| Run          | 51413543141                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | fbe31ef350e7963db07cce938a5d3afe0e066eb3 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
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

Latest release: 0.0.122, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/reeleehq/falaw && cd falaw
git checkout fbe31ef350e7963db07cce938a5d3afe0e066eb3
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
