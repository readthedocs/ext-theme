# ext-theme

The dashboard's templates, CSS and JavaScript, as a Django app (`readthedocsext.theme`) that readthedocs.org installs.

- Fomantic UI is the design system. Use an existing variation before adding CSS, and never use inline styles or `!important`.
- Name custom CSS as a variation on the Fomantic element it extends, like `.ui.invertable.image` or `.ui.labeled.image`, and keep it in that element's `.overrides` file in the theme.
- Take colors from the theme variables (`@primaryColor`, `@secondaryColor`), not hex values or named colors.
- In templates, use Django comments and named blocks, load tags explicitly, and wrap user-facing strings in `{% trans %}`.
- Rebuild and commit the theme's static assets after changing styles or JavaScript.

```bash
npm test                              # JavaScript tests with web-test-runner
npm run build                         # rebuild the static assets and the email template
npm run lint                          # prettier --check
tox -e lint                           # pre-commit on the files changed since main
```
