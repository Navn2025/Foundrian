# Fonts

Drop the licensed `.woff2` files here, using these exact names. The
`foundrian-fonts` plugin in `vite.config.ts` reads this directory and
generates an `@font-face` block for each file it finds, so a font activates
the moment you add it — no code change needed. The dev server restarts itself
on add/remove.

A face with no file here is never declared at all, which is why there are no
font errors in the console while you are still on the fallback stacks.

| File | Role | Fallback until present |
|---|---|---|
| `LaObrige.woff2` | hero display (headline, startup name) | Playfair Display → Didot → Georgia |
| `BrixDisplay.woff2` | secondary display (titles, questions, composer) | Fraunces → Recoleta → Georgia |
| `Umberto.woff2` | labels, eyebrows, buttons | Archivo → Helvetica Neue |
| `Amenti.woff2` | body and UI text | Futura → Century Gothic → system-ui |
| `Gondens.woff2` | numerals (cost total, stage counter) | Oswald → Arial Narrow |

## Notes

- **`.woff2` only.** If you have `.otf`/`.ttf`, convert them first
  (`fonttools`: `pyftsubset font.otf --flavor=woff2 --output-file=Name.woff2`,
  or any web font converter). Renaming the extension will not work — that is
  what produces `OTS parsing error: invalid sfntVersion`.
- Until a file exists, the dev server returns `index.html` for its path and the
  browser logs a decode error. Harmless; the fallback stack renders. The error
  disappears once the real file lands.
- One file per family is enough. If your license includes extra weights or an
  italic, add another `@font-face` block in `src/index.css` with the matching
  `font-weight` / `font-style`.
