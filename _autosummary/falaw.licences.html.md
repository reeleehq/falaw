# falaw.licences

One licence vocabulary for every falaw ledger (falaw#110).

Licences are named by an SPDX identifier where one exists and by a
`LicenseRef-*` identifier (SPDX’s own convention for bespoke terms) where it
does not. The terms ledger ([`falaw.terms`](falaw.terms.html.md#module-falaw.terms)) and the ComfyUI licence screen
([`falaw.comfyui.licences`](falaw.comfyui.licences.html.md#module-falaw.comfyui.licences)) validate against this one definition, so the
same licence is never spelled two ways.

The vocabulary itself lives in looks (`looks/data/licence_vocabulary.json`,
validated at import, looks#58): this module re-exports its names so the two
packages cannot disagree. To admit another SPDX id, add it there.

```pycon
>>> is_valid_licence("Apache-2.0")
True
>>> is_valid_licence("MIT OR Apache-2.0")
True
>>> is_valid_licence("flux-1-dev-non-commercial-license")
False
```

### Functions

| [`is_valid_licence`](#falaw.licences.is_valid_licence)(expression, \*[, known])   | Whether *expression* is `unknown`, or names from *known* / `LicenseRef-*` joined by `AND` / `OR` (parentheses ignored).   |
|----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| [`validate_licence`](#falaw.licences.validate_licence)(expression, \*[, known])   | *expression* itself, or `ValueError` saying how to spell it.                                                              |

### falaw.licences.is_valid_licence(expression, `*`, known=frozenset({'0BSD', 'AGPL-3.0-only', 'AGPL-3.0-or-later', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'BlueOak-1.0.0', 'CC-BY-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-SA-4.0', 'CC0-1.0', 'CDDL-1.0', 'EPL-2.0', 'GPL-2.0-only', 'GPL-2.0-or-later', 'GPL-3.0-only', 'GPL-3.0-or-later', 'ISC', 'LGPL-2.1-only', 'LGPL-2.1-or-later', 'LGPL-3.0-only', 'LGPL-3.0-or-later', 'MIT', 'MIT-0', 'MPL-2.0', 'Python-2.0', 'SSPL-1.0', 'Unlicense', 'WTFPL'}))

Whether *expression* is `unknown`, or names from *known* / `LicenseRef-*`
joined by `AND` / `OR` (parentheses ignored).

```pycon
>>> is_valid_licence("Apache-2.0")
True
>>> is_valid_licence("MIT OR LicenseRef-vendor-terms")
True
>>> is_valid_licence("BSD-4-Clause")
False
>>> is_valid_licence("flux-1-dev-non-commercial-license")
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### falaw.licences.validate_licence(expression, `*`, known=frozenset({'0BSD', 'AGPL-3.0-only', 'AGPL-3.0-or-later', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'BlueOak-1.0.0', 'CC-BY-4.0', 'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-SA-4.0', 'CC0-1.0', 'CDDL-1.0', 'EPL-2.0', 'GPL-2.0-only', 'GPL-2.0-or-later', 'GPL-3.0-only', 'GPL-3.0-or-later', 'ISC', 'LGPL-2.1-only', 'LGPL-2.1-or-later', 'LGPL-3.0-only', 'LGPL-3.0-or-later', 'MIT', 'MIT-0', 'MPL-2.0', 'Python-2.0', 'SSPL-1.0', 'Unlicense', 'WTFPL'}))

*expression* itself, or `ValueError` saying how to spell it.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
