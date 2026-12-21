# Doki Doki Majo Shinpan! English translation

Unofficial English fan translation of **Doki Doki Majo Shinpan!** (どきどきまじょしんぱん！, Nintendo DS, SNK Playmore):
the source text and tools that build the patch. Version {VERSION}.

**Just want to play?** Apply the xdelta patch from the release zip (see "Applying the patch" below). This repository
holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a save
helps most.

## Applying the patch

You need your own dump of the Japanese game, unmodified:

```
{BASE}
```

Apply `DokiDokiMajoShinpan_EN_v{VERSION}.xdelta` to it with xdelta3 or any xdelta GUI patcher (for example
Delta Patcher or xdeltaUI). The patched ROM must be:

```
{PATCHED}
```

Command line: `xdelta3 -d -s majo.nds DokiDokiMajoShinpan_EN_v{VERSION}.xdelta majo_en.nds`

## Translation status

| Part | Status |
|---|---|
| Dialogue and story (all chapters, prologue, epilogue) | Translated |
| Menus, items, system and save messages | Translated |
| Title screen, chapter cards, boss screens, banners and other graphics with text | Translated (redrawn) |
| Names and nameplates | Translated |
| Credits roll | Was already English |
| Songs and voiced lines | Left as in the original |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/doki-doki-majo-shinpan-en
cd doki-doki-majo-shinpan-en
# copy your dump to: rom/majo.nds
#   (134,217,728 bytes, SHA-1 3c1c66daf867c06a83deb4fac996c873679d7f2f; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/majo_en.nds
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SNK Playmore's and is included only so
the translation can be checked against it. Doki Doki Majo Shinpan! is (c) SNK Playmore; this project is not affiliated
with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
