# About this build

This documentation was built on **2026-12-23 08:15 UTC** from commit 073d3da on branch main, for **falaw 0.0.120** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 073d3da40e04de9b05af7e55af04e544c1757f6f |
| Branch              | main                                     |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/reeleehq/falaw        |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | reeleehq/falaw                                                                |
| Run          | 51283943451                                                                   |
| Ref          | refs/heads/main                                                               |
| Event commit | 073d3da40e04de9b05af7e55af04e544c1757f6f (in the history of the built commit) |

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

Latest release: 0.0.120, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/reeleehq/falaw && cd falaw
git checkout 073d3da40e04de9b05af7e55af04e544c1757f6f
pip install "epythet==0.2.26"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
