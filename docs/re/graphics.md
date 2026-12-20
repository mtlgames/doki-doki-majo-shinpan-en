# Graphics-Text Survey

Static visual sweep performed across **all 989 `NCGR`/`NCBR` assets** in `rom/majo.nds` (every UI, menu, map, card, tutorial, boss, object, credits, and event CG rendered via custom Nitro `RGCN` + `RLCN` + `RCSN`/`RECN` renderer and visually inspected).

## Nitro graphics formats in this ROM (verified)

1. **Linear 8bpp `NCBR` + `.NCLR` + `.dat` UV-rect table** (3D-engine textured quads / 2D bitmap sprites):
   - `RGCN` v`0x101`, `fmt=4` (8bpp), `flags=1` (linear row-major pixels).
   - Paired `.dat` layout (verified on `MainTitleObject_01.dat`, `DayInfo.dat`, `PrologueString.dat`): `u8 count`, followed by `count × (u8 x0, u8 y0, u8 x1, u8 y1, u8 flags)` (inclusive pixel UVs in the texture; animation/placement data may follow). Changing `x1` allows resizing English labels up to texture width!
2. **Linear 8bpp `NCBR` + `.NCLR` + `.NCER`** (OAM 1D-linear bitmap cells):
   - Used for chapter title cards (`TitleString_00..07`) and full-screen event CGs (`Bg/Talk/Event/Main`).
3. **Tiled 8bpp `NCGR` + `.NCLR` + `.NSCR`** (2D BG tilemaps):
   - Used for area/room map banners, search bottom-screen buttons, survival ranking table, boss skill cards, and boss tutorial screens.
4. **Tiled 8bpp `NCGR` + `.NCLR` + `.NCER`** (2D OAM cell sprites):
   - Used for Search/Boss character nameplates, Boss Lulu hint boxes, ExtraMode/FreeWitchCheck headers & prompts, BackUp logo, and GameOver gag animation.

## In-scope Japanese graphics-text assets (translate in Phase 6, re-import in Phase 7)

All paths are relative to `_Data/`.

| Group | Asset(s) | Format | Japanese Text Present | Notes |
|---|---|---|---|---|
| **Title menu** | `Title/MainTitleObject_01.NCBR` (+ `.dat`) | 128×256 lin 8b | `ニューゲーム`, `コンティニュー`, `サバイバル`, `フリー魔女チェック`, `エクストラエピソード` | `©SNK PLAYMORE` already EN. UV rects in `.dat` `[4..8]`. |
| **Prologue** | `scene/Object/PrologueString.NCBR` (+ `.dat`) | 128×256 lin 8b | `かつてこの世界には / ほんの少しだけ魔法があって / ほんの少しだけ魔女が住んでいました / やがてそんな魔女の存在さえ / 人々は忘れ去り・・・ / ・・・そして、現代――` | 8 texture slices (4 screens). Confirmed in `work/qa/smoke/final.png`. |
| **Chapter titles** | `scene/ChapterTitle/Object/TitleString_00.NCBR` .. `TitleString_07.NCBR` (8 files, + `.NCER`) | 256×H lin 8b + NCER | `第１話`–`第７話`, `最終話` + all 8 chapter subtitles (`まほはまほうの まじょしょうじょ`, `まじょがふざいの だいさいばん`, `まじょもしらない しんじじつ`, `みことまじょと めいどのはなし`, `まじょとやじゅうの よるばなし`, `きぐるみまじょが ふくしょざい`, `むすびぜんやの だいそうどう`, `まじょとあくじと だいだんえん`) | 2 NCER cells per file (#0 chapter num, #1 subtitle). |
| **AdvMove day/time HUD** | `AdvMove/DayInfo/DayInfo.NCBR` (+ `.dat`) | 128×256 lin 8b | `日目`, `午前`, `午後`, `放課後`, `真夜中` (`0`–`9` already EN) | Top/map day-and-time indicator. |
| **AdvMove menu icons** | `AdvMove/MenuIcon/Interface_00_00_00_m.NCBR` (+ `.dat`) | 128×256 lin 8b | `逆パンダ捕獲数`, `データ` | Reverse-panda counter & Data header. |
| **AdvMove menu icons** | `AdvMove/MenuIcon/Interface_00_00_01_m.NCBR` (+ `.dat`) | 128×256 lin 8b | `放課後`, `午後`, `午前`, `真夜中` (`MENU/BACK/LOAD/SAVE/ITEM/DATA` already EN) | Time-of-day badges on movement UI. |
| **AdvMove area map overlays** | `AdvMove/MainBack/AreaBg_00_00_s..05_s.NCGR`, `AreaBg_01_00_s.NCGR`, `AreaBg_01_03_s.NCGR` (8 files, + `.NSCR`) | 256×192 map 8b | `グラウンド周辺` (×2), `普通教室校舎`, `専門教室校舎`, `校門周辺` (×2), `商店街`, `住宅街` | Top-screen area name ribbons. |
| **AdvMove room banners** | `AdvMove/SubBack/TalkBg_*_s.NCGR` (35 of 39 files, + `.NSCR`) | 256×192 map 8b | `職員室`, `図書室`, `理科室`, `視聴覚室`, `保健室`, `音楽室`, `女子更衣室`, `廊下`, `３－Ａ前廊下`, `昇降口`, `校門前`, `時計塔前` (×2), `グラウンド` (×2), `屋上`, `体育倉庫前`, `体育倉庫`, `体育館`, `プール`, `食堂`, `購買部`, `渡り廊下`, `階段`, `帰り道`, `商店街`, `路地裏`, `神社`, `メイド喫茶`, `オフィス街`, `アクジの家`, `喫茶店`, `まほの家`, `２－Ｄ前廊下`, `１－Ｃ前廊下` | 4 files have no JP (`TalkBg_01_00_s` `3-A`, `01_11_s` blank, `04_00_s` `2-D`, `04_01_s` `1-C`). |
| **Search UI buttons** | `Bg/Search/Interface_02_01_s.NCGR` (+ `.NSCR`) | 256×192 map 8b | `調べる`, `取る`, `ログ` (`DOUBLE/SLIDE/START` already EN) | Top-screen search controls guide. |
| **Search character plates** | `Search/Interface_02_00_s.NCGR` (+ `.NCER`) | 256×176 tile 8b + NCER | Cells #23–#31: `西村アクジ`, `天使ルル`, `赤井まほ`, `安倍マリア`, `小田れんげ`, `御堂あやめ`, `望月ゆーま`, `綿引メリー`, `聖夜イブ` | 9 character nameplates shown on search screen. |
| **Trial item UI** | `Trial/TrialItem/Interface_01_00_m.NCBR` (+ `.dat`) | 128×256 lin 8b | `アイテム` | Witch Check item tray header. |
| **Free Witch Check select** | `TrialCharaSelect/Interface/Interface_08_00_03_m.NCBR`, `Interface_08_00_04_m.NCBR` (2 files, + `.dat`) | 128×256 lin 8b | Vertical nameplates: `赤井まほ`, `安倍マリア`, `小田れんげ`, `御堂あやめ`, `望月ゆーま`, `綿引メリー`, `聖夜イブ`, `聖夜ノエル` (`BACK` already EN) | Character selection strips. |
| **Free Witch Check header** | `TrialCharaSelect/Interface/Interface_08_00_s.NCGR` (+ `.NCER`) | 256×128 tile 8b + NCER | #0 `フリー魔女チェック`, #3 `どの娘にするですかー？`, #4 `好きな子を選ぶのです！` | Top-screen header & Lulu prompts. |
| **Boss VS splash** | `Boss/BattleDirectMsg/BossVs_01_00_1m..07_1m.NCBR` (8 files, + `.dat`) | 128×256 lin 8b | Vertical `VS 赤井まほ`, `VS 安倍マリア`, `VS 小田れんげ`, `VS 御堂あやめ`, `VS 望月ゆーま`, `VS 綿引メリー`, `VS 聖夜イブ`, `VS 聖夜ノエル` | Pre-boss VS banners (`*_0m` are character art only). |
| **Boss skill cards** | `Boss/BossSubBg/Interface_04_01_00_s..07_s.NCGR` (8 files, + `.NSCR`) | 256×192 map 8b | Partner/character ability names & descriptions (`天使剣`, `ルルアタック`, `マジックミサイル`, `フラスコ赤液体/黄液体`, `サイコリフレクター/サイコボール`, `式神`, `格闘/衝撃波`, `メテオ/ドッペルゲンガー`, `天の裁き/浄化`) | Top-screen boss controls reference (`SLIDE/CHARGE/TOUCH/KEEP` already EN). |
| **Boss nameplates** | `Boss/BossSubObj/Interface_04_00_s.NCGR` (+ `.NCER`) | 256×144 tile 8b + NCER | Cells #13–#20: `西村アクジ&ルル`, `赤井まほ`, `安倍マリア`, `小田れんげ`, `御堂あやめ`, `望月ゆーま`, `綿引メリー`, `聖夜イブ` | Top-screen active partner nameplates. |
| **Boss Lulu hints** | `Boss/BossSubObj/Interface_04_00_00_s..07_s.NCGR` (8 files, + `.NCER`) | 256×128 tile 8b + NCER | 2 hint cells per boss (16 total), e.g. `放ってくるマジックミサイルは天使剣で斬れば跳ね返せます！` | Top-screen boss strategy advice from Lulu. |
| **Boss tutorial diagrams** | `Bg/Talk/Event/Sub/TalkBg_04_00_s..04_s.NCGR` (5 files, + `.NSCR`) | 256×192 map 8b | `04_00`: `キャラクター切り替え`, `ターゲットHPゲージ`, `シモベHPゲージ`, `リロードゲージ`, `MPゲージ`; `04_01`: `スライド`; `04_02`: `スライド！`; `04_03`: `チャージ`; `04_04`: `いくですよ〜！` | In-story boss battle tutorial top-screen diagrams. |
| **Save / Load UI** | `BackUp/Obj/interface_06_00_m.NCBR` (+ `.dat`) | 128×256 lin 8b | `セーブ`, `ロード` (`BACK/empty/PLAY TIME/SLOT 1-3` already EN) | Save/Load screen headers. |
| **Extra Mode header** | `ExtraMode/OBJ/Interface_09_00_s.NCGR` (+ `.NCER`) | 256×120 tile 8b + NCER | #0 `エクストラエピソード`, #3 `どれを見るですかー？`, #4 `お話を選ぶのですよー。` | Top-screen header & Lulu prompts. |
| **Survival Ranking** | `SurvivalRank/Interface_07_00_m.NCBR` (+ `.dat`) | 128×256 lin 8b | `サバイバルスタート` (`BACK` already EN) | Start button on survival screen. |
| **Survival Ranking table** | `SurvivalRank/Interface_07_01_s.NCGR` (+ `.NSCR`) | 256×192 map 8b | `1位`–`5位`, `人抜き` (`PLAY TIME` already EN) | Top-screen ranking board. |
| **Game Over UI** | `GameOver/OBJ/Interface_05_00_m.NCBR` (+ `.dat`) | 128×256 lin 8b | `ゲームオーバー` (vertical), `リトライ`, `タイトル` | Game Over title & buttons. |
| **Game Over gag SFX** | `GameOver/OBJ/Interface_05_00_s.NCGR` (+ `.NCER`) | 256×336 tile 8b + NCER | Cells #4–#7 (`ウ`, `フ`, `ア`, `ハ`), #71–#73 (`にょへー!!`) | Small comic SFX during top-screen gag animation. |
| **Story event prop CGs** | `Bg/Talk/Event/Main/TalkBg_01_13_m.NCBR`, `01_21_m.NCBR`, `01_22_m.NCBR`, `02_12_m.NCBR` (+ `.NCER`); `scene/Object/ItemObj_Yamada.NCBR` | lin 8b + NCER / UV | Tabloid (`フライングヒューマノイド出現か？`), UMA newspaper (`UMA! 街は大パニック！`), magazine (`月夜を駆ける黒い影!!`), Yamada ID (`KIICHIRO-YAMADA` + `山田喜一郎 男 48歳`) | Story CG props; redraw key headlines/fields cleanly over art. |

**Total in-scope Japanese graphics files:** **~103 files** across 25 logical groups (of which 43 are uniform area/room map ribbons and 16 are boss sub-screen cards/hints, well-suited to templated batch generation in Phase 6).

## Assets verified already English, kept Japanese per D5, or no text

- **Kept Japanese per D5** (game title logo has no official English version):
  - `Title/MainTitleObject_00.NCGR` (+ `.NCER`), `BackUp/Obj/Interface_06_00_s.NCGR` (#0 logo; #2 `DOKIMAJO!` is already EN), `Bg/Talk/Normal/Sub/TalkBg_00_00_s.NCGR`.
- **Already English (no changes needed):**
  - `StaffRoll/StaffImage_00.NCBR` .. `StaffImage_15.NCBR` (all 16 credits screens are already in English!).
  - `Logo/SnkLogoBg.NCGR`, `Logo/criware256x192sw.NCGR`.
  - `Talk/Interface_02_00_m.NCBR` (`L`, `R`, `BACK`), `ExtraMode/OBJ/Interface_09_00_m.NCBR` (`0-9`, `BACK`), `AdvMove/SchoolParts/SchoolObject_00.NCBR` (`1F`, `2F`, `3F`), `SurvivalRank/Interface_07_00_s.NCGR` (digits), `Boss/BossEffect/BossCommonEffect00_02.NCBR` (`RELOAD!`), `Boss/BossEffect/BossEffect01..08_00.NCBR` (character names already Romanized), `scene/Object/Ending_Image00..01.NCBR` (`Fin`).
- **Unused / unreferenced dev assets (confirmed zero refs in `arm9.bin`):**
  - `Bg/Field/Field00.NCGR`, `Bg/Field/Field01.NCGR` (`3-A`, `保健室` placeholder test BGs), `effect/tex/tex_test1.NCBR`, `effect/tex/tex_test2.NCBR`.
- **Art-only (verified no UI text):**
  - `Bg/Search/Interface_02_02_00..08_s.NCGR` (top-screen character portrait strips), `Trial/CharaEffect/*` (90 facial/body animation sheets), `CharaBustUp/*` (character portraits), `Trial/Character/*` (Witch Check character sprites), `Boss/BattleField/*`, `Boss/BossData/*`, `Bg/Talk/Normal/Main/*` (room backgrounds), remaining `scene/Object/*` (scene props/pandas; `ItemObj_13` ofuda charms and `ItemObj_27` tiny `ぷにー` are environmental art).
