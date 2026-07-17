# Internationalization architecture

## Supported locales and canonical routes

The static client supports English (`en`) and Simplified Chinese (`zh-Hans`).
Every public and authenticated view has a locale-prefixed canonical route:

- `/en`, `/en/model`, `/en/guide`, `/en/formats`, `/en/login`, `/en/explorer`;
- `/zh-Hans` and the corresponding Simplified Chinese paths.

An unprefixed path redirects once to the saved preference or browser-language
choice. The language switch replaces only the first path segment and preserves
the remaining path, query and fragment. `document.documentElement.lang` follows
the route. Locale preference in `localStorage` is optional and never controls
scientific identity.

## Presentation-only boundary

React Intl/FormatJS is used only for presentation. Message catalogs live in
`web/src/i18n/messages/`; `en.json` is the key reference and `zh-Hans.json` must
have exactly the same nonempty keys. Stable operation names, case IDs, error
codes, units, JSON fields, numerical values, request canonicalization, SHA-256
identities, CSV/NPZ content and GEQDSK bytes are never translated.

Locale is deliberately absent from Kernel and target-design request contracts.
Browser tests submit the same target in both languages and compare canonical
payload bytes. A language change may reformat visible numbers, but request
builders always consume locale-independent JavaScript numbers and stable enum
values.

## Catalog gate

Run:

```bash
cd web
npm run i18n:check
```

The gate checks catalog shape and exact key parity, then asks the pinned
FormatJS CLI to compile both ICU catalogs. Unit tests cover path selection and
route preservation. Playwright covers public/protected pages, long Chinese
labels, desktop/tablet/mobile/200-percent reflow, accessibility and identical
scientific payloads.

Official implementation references are the
[React Intl documentation](https://formatjs.github.io/docs/react-intl/) and
[FormatJS CLI documentation](https://formatjs.github.io/docs/tooling/cli/).

## Adding a language

1. Add the locale to `SUPPORTED_LOCALES` and the catalog map.
2. Add a complete catalog with the exact English key set.
3. Add canonical route, switch, payload-invariance and responsive tests.
4. Translate product prose only; preserve scientific symbols, codes and units.
5. Run unit, build, visual and live-browser gates before deployment.

Machine translation alone is not acceptance evidence for physics warnings or
failure states. Those strings require human-readable terminology review.
