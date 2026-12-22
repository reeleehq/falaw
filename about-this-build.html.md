# About this build

This documentation was built on **2026-12-22 01:53 UTC** from commit 13b79d0 on branch main, for **falaw 0.0.116** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 13b79d04bfe4a1238f30c88a541dad0ac5647aa9 |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/falaw        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/falaw                                                                |
| Run          | 50948501152                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 13b79d04bfe4a1238f30c88a541dad0ac5647aa9 (in the history of the built commit) |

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

Latest release: 0.0.116, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/reeleehq/falaw && cd falaw
git checkout 13b79d04bfe4a1238f30c88a541dad0ac5647aa9
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
