# Glossary - Doki Doki Majo Shinpan! (NDS)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`tools/batches.py check` enforces each row: when the JP form appears in a line, the EN form must appear in its
English, and no Avoid spelling may.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Akuji-kun, Maho-chan, Eve-sensei, Lulu-sama, Nishimura-senpai). Name order: Western
  (given name first): 赤井まほ -> Maho Akai. A bare family name stays bare (西村 -> Nishimura). (D1)
- Romanisation source: official English names where they exist, else the earlier fan patch, else Hepburn without
  macrons (Chonan, not Chounan; Yuma, not Yuuma). (D2)
- Credits: English (already English in the ROM). (D3)
- Register / flavour: light Japanese flavour (honorifics, -sensei, -senpai, food and festival names kept where an
  English reader knows them: Tanabata, White Day, omamori explained once as "good-luck charm"). Sound effects: plain
  English words, *thud* style where a line is only an SFX.
- Abbreviations: none. Full names and terms everywhere; engine work over shortening. (D4)

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> "..." (titles of shows, signs, PA lines), ・・・/… -> ..., ！？ -> ?!,
  ！！ -> !!, ― -> --, 〜/ー stretched at line end -> ~ (cutesy speech only). ASCII only, plus ♪.
- Voices: `docs/style-reference.md`. Per-chapter characters and puns: `docs/notes/`.
- Lulu calls herself ルル / ルル様 in third person: "Lulu" / "Lulu-sama" ("Lulu-sama will allow it!").
- シモベ (Lulu's word for Akuji) -> "minion"; 愚民 -> "peon".
- Narration with no speaker is Akuji's first-person inner voice unless it is plainly a system notice.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 西村アクジ | Akuji Nishimura | 66px | protagonist, self-styled "mild delinquent" (ちょい悪), uses オレ | Nishimura Akuji |
| アクジ | Akuji | | | Akuzi, Acuji |
| 西村 | Nishimura | | how classmates and teachers address him | |
| 天使ルル | Angel Lulu | 66px | nameplate; in dialogue just "Lulu" | Ruru, Lulu Tenshi |
| ルル | Lulu | | angel partner, female, third-person speech | Ruru |
| 赤井まほ | Maho Akai | 66px | ch.0 witch, cheerleader; really a child witch | Akai Maho |
| まほ | Maho | | | Mahou |
| 赤井 | Akai | | | |
| 安倍マリア | Maria Abe | 66px | class rep, Occult Club head, glasses | Abe Maria |
| マリア | Maria | | | Mariya |
| 安倍 | Abe | | | |
| 小田れんげ | Renge Oda | 66px | | Oda Renge |
| れんげ | Renge | | | |
| 小田 | Oda | | | |
| 御堂あやめ | Ayame Mido | 66px | shrine girl, works at a maid cafe | Midou, Midoh, Mido Ayame |
| あやめ | Ayame | | | |
| 御堂 | Mido | | | Midou |
| 望月ゆーま | Yuma Mochizuki | 66px | pajama girl; UMA pun on her name | Yuuma, Yûma, Mochizuki Yuma |
| ゆーま | Yuma | | | Yuuma |
| 望月 | Mochizuki | | | |
| 綿引メリー | Merry Watabiki | 66px | | Mary, Meri, Watahiki |
| メリー | Merry | | | Mary, Meri |
| 綿引 | Watabiki | | | Watahiki |
| 聖夜イブ | Eve Seiya | 66px | teacher; Noel's sister | Ibu, Seiya Eve |
| イブ | Eve | | | Ibu |
| 聖夜ノエル | Noel Seiya | 66px | Eve's sister | Noeru |
| ノエル | Noel | | | Noeru |
| 聖夜 | Seiya | | family name of Eve and Noel | |
| 紫仔ゆかり | Yukari Shiko | 66px | cheerleader, Akuji's classmate | Shishi |
| ゆかり | Yukari | | | |
| 紫仔 | Shiko | | | Shishi |
| 代千ちよ | Chiyo Daisen | 66px | cheerleader, calls Akuji "Stalker-senpai" | Daichi, Chio |
| ちよ | Chiyo | | | Chio |
| 代千 | Daisen | | | Daichi |
| 狩枝えりか | Erika Karieda | 66px | | |
| えりか | Erika | | | |
| 浪丘オミナ | Omina Namioka | 66px | | |
| オミナ | Omina | | | |
| 長南みなみ | Minami Chonan | 66px | | Chounan |
| 長南 | Chonan | | | Chounan |
| みなみ | Minami | | | |
| 柾楽マサル | Masaru Masara | 66px | eccentric schoolmate, breathy "afu" tic | Masaraku |
| マサル | Masaru | | | |
| 柾楽 | Masara | | | Masaraku |
| 山田喜一郎 | Kiichiro Yamada | 66px | salaryman turned "Good Person" | Yamada Kiichiro |
| 喜一郎 | Kiichiro | | | |
| 大天使 | Archangel | | head of the angels | |
| 黒アクジ | Black Akuji | | | Dark Akuji |
| 白アクジ | White Akuji | | | |
| 小アクジ | Little Akuji | | | Mini Akuji |
| ねおぽけくん / ねおぽけクン / ネオポケ | Neo-Poke | | mascot creature, ends lines with ニョ ("nyo") | Neopoke |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天使界 | Angel Realm | | world of the angels | Heaven Realm, Angel World |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 魔女神判 | Witch Trial | | the ritual (title pun on 審判) | Witch Judgment |
| 魔女チェック | Witch Check | | the touch-screen search in a trial | |
| 逆パンダ | Reverse Panda | | collectible creatures | Inverse Panda, Reverse-Panda |
| 天使剣 | Angel Sword | | | Angel Blade |
| 善人 | Good Person | | brainwashed state; capitalised | |
| 魔力 | magic | | "magical power" where needed | mana |

## Decisions from earlier batches
- w0 マッドマン (CharaName 0284) -> Mudman (speaker label only; revisit when its scene is translated).
