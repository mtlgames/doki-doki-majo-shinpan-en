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
| 望月ゆーま | Yuma Mochizuki | 66px | BOY (feminine-looking, ボク, 男同士 at Chapter05/06/01_2_000:04B7), pajamas, bandaged; UMA pun on his name; he/him | Yuuma, Yûma, Mochizuki Yuma |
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

## Terms (merged from the chapter notes, wave 1)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 天界 | Heaven | | Angelic sky realm, distinct from Angel Realm (Ch.01-02) | Angel Realm, Heaven Realm |
| 魔女界 | Witch World | | Home realm of witches (Ch.01, 03, 05, 07) | Witch Realm |
| 人間界 | Human World | | Mortal realm where story occurs (Ch.00, 07) | Human Realm |
| 悪魔界 | Demon Realm | | Realm of demons in lore (Ch.07) | Demon World |
| プルマージュ | Plumage | | God of the Angel Realm (Ch.00) | Purumaju, Lord Purumaju, Lord Plumage |
| 熾天使 | Seraph | | Noel's true angelic choir rank (Ch.07) | |
| 天使長 | Head Angel | | Title of the angels' leader (Ch.00); the Archangel holds it | |
| 究極の善人 | Ultimate Good Person | | Extreme brainwashed cultist state (Ch.00) | ultimate good person |
| 魔女の印 | Witch's Mark | | Hidden crest proving witch identity (Ch.00-02, 05-07, Trials) | Witch Mark |
| 聖印 | Sacred Mark | | Angelic mark darkening upon sin (Ch.07, Trials) | Holy Mark, Witch's Mark |
| 天使の印 | Angel's Mark | | Alternate name for Sacred Mark (Ch.07) | Angel Mark |
| 魔女裁判 | witch hunt | | Eve's term for baseless accusation (Ch.06) | Witch Trial, Witch Judgment |
| 契約 | contract | | Binding pact with Angel Realm (Ch.00-07) | pact |
| 契約者 | contractor | | Human or witch under contract (Ch.01-07) | pact holder |
| 巫力 | spiritual power | | Sacred power opposing witch magic (Ch.03, 06-07) | Shrine Power, Miko power, furyoku, Divine Power |
| 式神 | shikigami | | Paper-talisman spirit familiar Ayame summons (Ch.03, 07) | paper spirit, spirit familiar |
| 智の迷宮 | Labyrinth of Wisdom | | Noel's forbidden campus-rewriting spell (Ch.07) | Maze of Wisdom |
| 本の壁 | Wall of Books | | Adaptive paper barrier blocking stairs (Ch.07) | Book Wall |
| 魔男 | warlock | | Lulu's coined term for male witch (Ch.06) | man-witch, male witch |
| ＵＭＡ | UMA | | Cryptid acronym punning on Yuma (Ch.04, 06) | cryptid |
| ユーマ | UMA | | Kana spelling of cryptid acronym (Ch.04) | Yuma |
| トルカ | toruka | | Energy unit on Maria's crystal ball (Ch.00-01) | Toruka, tolka |
| エンゼ | Enze | | Angel Realm currency punning on yen (Ch.01-05, 07) | yen-gels, en-gels, yen |
| エンゼルペーパー | Angel Paper | | Mission intel dossier from Heaven (Ch.00) | Angel's Paper |
| エンペ | Angel Paper | | Lulu's shorthand for Angel Paper (Ch.03) | Enpe, A-Paper |
| オカルト研究会 | Occult Research Club | | Maria's school occult club (Ch.01-08) | Occult Research Society |
| オカ研 | Occult Club | | Short name for Maria's club (Ch.00-08) | OR Club, ORC |
| アンチオカルト研究会 | Anti-Occult Research Club | | Rival anti-occult club gag (Ch.05) | Anti-Occult Research Society |
| アンチオカ研 | Anti-Occult Club | | Short name for anti-occult club (Ch.03) | Anti-ORC |
| ＵＭＡ捜索隊 | UMA Search Squad | | Maria's after-school cryptid stakeout team (Ch.04) | Cryptid Search Squad |
| バスゲット部 | Bass-ketball Club | | Fishing club punning on Basketball Club (Ch.03, 05) | Basketball Club, Bass-Get Club, Bass-Catch Club |
| 星嶺鷹守学園 | Seirei Takagami Academy | | Main high school attended by cast (Ch.03-04) | Seirei Takamori Academy |
| ミス・タカガミ | Miss Takagami | | School pageant title Eve won (Ch.04) | Miss Takamori |
| 御堂神社 | Mido Shrine | | Ayame's family Shinto shrine (Ch.03, 05-06) | Midou Shrine, Midoh Shrine |
| 購買部 | School Store | | Shady curio shop inside school (Ch.01-07) | Campus Store, School Shop |
| オフィス街 | Office District | | Area where Yuma patrols nightly (Ch.04) | Business District |
| 桜の園 | Cherry Blossom Garden | | Lulu's sleazy name for girls' locker room (Ch.00-01) | The Cherry Orchard, Garden of Maidens |
| フラワーショップＡＫＡＳＥ | Flower Shop AKASE | | Phone-gag florist selling street-fight plants (Ch.02-06) | Akase Flower Shop |
| １０７円ショップ | 107-Yen Shop | | Running parody of 100-yen discount shops (Ch.00, 06) | 107 Yen Shop, 100-Yen Shop |
| 司書さん | Ms. Librarian | | Akuji's title-nickname for Noel (Ch.04-05, 08) | Librarian-san |
| 安倍まりあ | Maria Abe | | Variant hiragana spelling of Maria Abe (Ch.01) | Abe Maria, Mariya Abe |
| メリィ | Merry | | Variant katakana spelling of Merry (Ch.04-08, Trials) | Mary, Meri, Mery |
| メリィたん | Merry-tan | | Merry's baby-talk third-person nickname (Ch.05-08, Trials) | Merry-kins, Mary-tan, Meri-tan |
| メリーたん | Merry-tan | | Renge's nickname for Merry (Ch.07) | Merry-kins, Mary-tan, Meri-tan |
| れんげどん | Renge-don | | Renge's quirky third-person self-nickname (Ch.02-08, Trials) | ol' Renge, Rengedon |
| あーたん | Ah-tan | | Renge's cutesy nickname for Akuji (Ch.02-08) | A-tan, Aa-tan, Ā-tan |
| まほたん | Maho-tan | | Renge's nickname for Maho (Ch.02, 04, 07-08) | Mahotan |
| ルーたん | Lu-tan | | Renge's nickname for Lulu (Ch.03, 07-08) | Ru-tan, Roo-tan, Lutan |
| るーたん | Lu-tan | | Hiragana variant of Renge's Lulu nickname (Ch.07) | Ru-tan, Roo-tan, Lutan |
| ルルたん | Lulu-tan | | Cute nickname for Lulu (Ch.06, 08) | Ruru-tan, Lulutan |
| ゆーまたん | Yuma-tan | | Renge's nickname for Yuma (Ch.05, 07) | Yuuma-tan, Yumatan |
| ルルちん | Lulu-chin | | Maria's nickname for Lulu (Ch.03-08) | Ruru-chin, Lulubell, Lil' Lulu |
| れんげちん | Renge-chin | | Maria's nickname for Renge (Ch.02-04, 07) | Rengechin |
| ゆーまちん | Yuma-chin | | Maria's nickname for Yuma (Ch.04-05, 07) | Yuuma-chin, Yumachin |
| メリーちん | Merry-chin | | Maria's nickname for Merry (Ch.06-07) | Mary-chin, Meri-chin |
| ちょい悪 | mild delinquent | | Akuji's self-styled bad-boy persona (Ch.00-08) | bad-boy lite, semi-delinquent, mildly bad |
| オヤジ天使 | dirty-old-man angel | | Akuji's nickname for lecherous Lulu (Ch.00-01, 04-06, 08) | pervy geezer angel |
| 駄天使 | failed angel | | Akuji's pun insult for Lulu (Ch.01, 04-05) | fallen angel, deadbeat angel, flop angel, fail-angel, useless angel |
| ストーカーセンパイ | Stalker-senpai | | Chiyo's teasing nickname for Akuji (Ch.00, 03) | Stalker-Senpai, Stalker Senpai |
| メガネっ娘 | Glasses Girl | | Lulu's nickname for Maria (Ch.00-01) | Four-Eyes |
| 孤高の大魔女 | Solitary Great Witch | | Maria's theatrical witch-persona title (Ch.01) | Lone Great Witch |
| 大魔女 | Great Witch | | Maria's self-styled witch title (Ch.01-02) | Archwitch, Grand Witch |
| フトル君 | Fatty-kun | | Lulu's weight-pun nickname for Masaru (Ch.03, 07) | Tubby, Tubby-kun, Futoru-kun |
| ゲーオタ | game otaku | | Label and nickname for Renge (Ch.02, 06-08) | game nerd, gaming nerd |
| ゲーム戦士 | Game Warrior | | Renge's self-proclaimed gamer title (Ch.02-03) | Gamer Warrior |
| 巫女魔女 | shrine maiden witch | | Lulu's nickname for Ayame (Ch.03, 06) | miko-witch, Miko Witch |
| パツキン美女 | blonde bombshell | | Lulu's slang nickname for Eve (Ch.01, 03-05) | blonde beauty |
| ニセ中国人 | fake Chinese | | Akuji's nickname for store clerk (Ch.05, 07) | faux Chinese |
| 幼天使 | little angel | | Masaru's creepy nickname for Lulu (Ch.01, 03, 05) | child angel |
| ドキュッチョ | punky-wunks | | Masaru's quirky slang for delinquents (Ch.01, 03) | DQN, dokyuccho |
| 黒い悪魔 | black devil | | Running euphemism for cockroaches (Ch.01-02) | cockroach |
| 精霊戦士 | Spirit Warrior | | Mudman's self-proclaimed warrior title (Ch.03-06) | Spirit Fighter |
| 大地神ファーファ | Earth God Fafa | | Mudman's deity from World Heroes (Ch.03-04) | Earth God Fafaa |
| カルマレーザー | Karma Laser | | Lulu's forced-goodness beam attack (Ch.01-02, 07) | Karma Beam |
| ピポッドハンマー | Pipod Hammer | | Lulu's angelic hammer gadget (Ch.00, 07) | Pippod Hammer, Pipot Hammer |
| エンゼルセンサー | Angel Sensor | | Lulu's angelic bio-scanner gadget (Ch.00-01) | Angel Scanner |
| エンゼル３分カメラ | Angel 3-Minute Camera | | Lulu's instant camera gadget (Ch.00) | Angel Three-Minute Camera |
| エンゼル１分カメラ | Angel 1-Minute Camera | | Lulu's non-waterproof instant camera (Ch.05) | Angel One-Minute Camera |
| 物理剣モード | Physical Sword Mode | | Lethal mode of Angel Sword (Ch.00) | Physical Mode |
| 魔法剣モード | Magic Sword Mode | | Non-lethal mode of Angel Sword (Ch.00) | Magic Mode |
| デュランダルレプリカ | Durandal Replica | | True model name of Angel Sword (Ch.07) | Replica Durandal |
| マジックミサイル | Magic Missile | | Maho's signature battle spell (Ch.00) | Magic Missiles |
| マジックシェルター | Magic Shelter | | Renge's unconscious invisible barrier spell (Ch.02) | Magic Barrier |
| 魔女診断のお札 | Witch-Diagnosis Talisman | | Junk talismans Maria puts on Maho's desk (Ch.01) | Witch Diagnosis Charm |
| 魔法陣 | magic circle | | Occult diagram drawn around school (Ch.01, Trials) | magic array |
| 魔方陣 | magic circle | | Variant kanji spelling of magic circle (Trials) | magic square, magic array |
| 魔術書 | grimoire | | Lulu's spellbook confiscated by Maria (Ch.01) | spellbook |
| 天使日報 | Angel Daily Report | | Lulu's diary inside her grimoire (Ch.01) | Angel Diary |
| きぐるみ | mascot suit | | Merry's full-body plush animal costume (Ch.04-08) | kigurumi, plush costume, plush suit, animal suit |
| 手のアイコン | Hand Icon | | Witch Check touch/stroke tutorial icon (Trials) | Touch Icon |
| 瞳アイコン | Eye Icon | | Witch Check look/inspect tutorial icon (Trials) | Look Icon |
| 口のアイコン | Mouth Icon | | Witch Check blow tutorial icon (Trials) | Blow Icon |
| スマイルアイコン | Smile Icon | | Witch Check smile tutorial icon (Trials) | Face Icon |
| アイテムアイコン | Item Icon | | Witch Check evidence tutorial icon (Trials) | Evidence Icon |
| イブローニュ | Ivrogne | | Lulu's French name for beer (Ch.00-02, 04-06, 08) | Ivronyu, ivrogne |
| フェーブ豆 | feve beans | | Lulu's French name for edamame (Ch.00-01, 04-05, 08) | fava beans, Fève beans, broad beans |
| ホワイトキングチェスト | White King Chest | | Akuji's childhood name for bluish dresser (Ch.00-06) | White King Dresser |
| 魔女界の掟 | Laws of the Witch World | | Maho's RPG-tactics wall rules (Ch.01, 03, 05) | Witch World Rules |
| 月刊ヌゥー | Monthly Nuu | | Parody of occult magazine Monthly Mu (Ch.01, 03-05) | Monthly Mu, Monthly Nu |
| 週刊ヌゥー | Weekly Nuu | | Weekly edition of occult magazine (Ch.05) | Weekly Mu, Weekly Nu |
| 増刊ＮＵＵ | Special Issue NUU | | Special edition of occult magazine (Ch.05) | Special Issue MU, Extra NUU |
| サクラ姫と８つの桃 | Princess Sakura and the 8 Peaches | | Cute picture book Ayame secretly reads (Ch.03, 06); digit as in the JP, so it fits the 168 px choice box | Sakura-hime and the Eight Peaches, Princess Sakura and the Eight Peaches |
| ＭＭＦＩＬＥ | M.M. File | | Maria's Seven School Mysteries notebook (Ch.03) | MM File |
| マリアミステリーファイル | Maria Mystery File | | Full name of Maria's mystery notebook (Ch.03) | Maria's Mystery File |
| おかえりなさいまセット | Welcome-Home-Master Set | | Maid-cafe pun combo meal (Ch.05-06) | Welcome-Home-Ma-Set |
| ラキラキ巫女祭壇 | Lucky-Lucky Miko Altar | 136px | Self-parody game title (Ch.02, 08, Extra episode 13); also ラキラキ♪　巫女祭壇 -> Lucky-Lucky♪ Miko Altar | Raki-Raki Miko Saidan, Shrine Maiden Altar |
| ラキ巫女 | Lucky-Miko | | Shorthand for self-parody shrine game (Ch.08) | Raki-Miko |
| 麻宮アテナ | Athena Asamiya | | Real SNK heroine referenced by Renge (Ch.03, 08) | Asamiya Athena |
| アテナ | Athena | | Real SNK game and character (Ch.01-03, 05, 08) | Atena |
| ラルフ | Ralf | | Ikari Warriors and SNK soldier (Ch.07-08) | Ralph |
| クラーク | Clark | | Ikari Warriors and SNK soldier (Ch.07-08) | Clarke |
| 羅将神ミヅキ | Mizuki Rashojin | | Demonic Samurai Shodown boss in skit (Ch.08) | Rashojin Mizuki, Mizuki Rashōjin |
| ネオジオ | Neo Geo | | SNK arcade and console hardware (Ch.06, 08) | NEOGEO, Neo-Geo |
| ネオジォ | Neo Geo | | Variant spelling in Renge's pun (Ch.02) | Neo Gio, Neogeo |
| ネオジオポケット | Neo Geo Pocket | | SNK handheld gaming console (Ch.03, 08) | Neogeo Pocket, Neo-Geo Pocket |
| ネオジオフリーク | Neo Geo Freak | | Real SNK gaming magazine (Ch.03-06) | Neogeo Freak, Neo-Geo Freak |
| ＭＶＳ | MVS | | Neo Geo arcade board system (Ch.03, 08) | Multi Video System |
| ＡＳＯ | ASO | | Classic SNK arcade shoot-'em-up (Ch.03, 08) | Alpha Mission |
| サイコソルジャー | Psycho Soldier | | Classic SNK arcade action game (Ch.02-04) | Psycho Soldiers |
| 怒～ＩＫＡＲＩ～ | Ikari Warriors | | Classic SNK military arcade game (Ch.07-08) | IKARI Warriors |
| サムライスピリッツ | Samurai Shodown | | Classic SNK weapon-fighting series (Ch.08) | Samurai Spirits |
| サムスピ | Samurai Shodown | | Shorthand for Samurai Shodown series (Ch.08) | SamSho, SamSpi, Samurai Spirits |
| キングオブファイターズ | The King of Fighters | | Classic SNK fighting game series (Ch.03, 05, 08) | KOF, King of Fighters |
| 餓狼伝説 | Fatal Fury | | Classic SNK fighting game series (Ch.05, 08) | Garou Densetsu |
| インド人を右に！ | Turn the Indian to the right! | | Famous Gamest magazine misprint gag (Ch.02, 04) | Turn the steering wheel right! |
| 体育倉庫 | gym storehouse | | recurring location; key and photo items | storage shed, storeroom |
| 魔力の欠片 | Magic Shard | | item (Ch.02) | Magic Fragment |
| メイド姿の写真 | Maid Outfit Photo | | item (Ch.03) | Maid Photo |
| マッホマン | Machoman | | Mudman's hero alias (Ch.03-06); マッドマン = Mudman (World Heroes) | Mahhoman |
| マッドマン | Mudman | | World Heroes character (nameplate) | Madman |
| 紋章 | crest | | witch's crest on the body (Ch.00) | emblem |

## Terms from translator reports (wave 1, b001-b048)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| オカルト委員長 | Occult Prez | | Maria's title (Ch.00-) | |
| エンゼルボイス | Angel Voice | | Lulu's ability | |
| 浄化の光 | Light of Purification | | | |
| コックリさん | Kokkuri-san | | Ouija-like ritual | |
| 魔力の欠片の集合体 | Magic Shard Aggregate | | item (Ch.02) | Magic Fragment |
| 帰宅部 | Go-Home Club | | | |
| 星のカギ | Star Key | | item (Ch.00) | |
| Ｘ帝王 | Emperor X | | Ch.03 | |
| Ｒ皇帝 | Kaiser R | | Ch.03 | |
| 絵馬 | wooden prayer plaque | | | |
| 賽銭箱 | offering box | | | |
| 肉まん | steamed pork bun | | | |
| 安井スーパー | Yasui Supermarket | | | |
| 珍獣図鑑 | Encyclopedia of Rare Beasts | | book | |
| 新魔法用語辞書 | New Dictionary of Magic Terms | | book | |
| 子供魔女の写真 | Photo of the Child Witch | | item | |

## Terms from translator reports (wave 2, b093-b190)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 短冊 | wish strip | | Tanabata paper strip (Ch.08) | tanzaku |
| 岩マグロの生態 | The Ecology of the Rock Tuna | | graffiti puzzle book (Ch.06) | |
| 学園防衛隊 | Academy Defense Force | | Ch.07 | |
| ブラックメリー | Black Merry | | Ch.07 | |
| 雨奏カナ | Kana Uso | | Ch.07 name tag | |
| 世界の不思議大全集 | Complete Encyclopedia of World Mysteries | | book (Ch.08) | |
| 世界の天使名鑑 | Directory of the World's Angels | | book (Ch.08) | |
| 冥土ラーメン | Maid-to-Die Ramen | | maid cafe menu (Ch.05) | |
| 疾風突き | Gale Thrust | | Akuji's "secret technique" (Ch.05) | |
| フライング・ヒューマノイド | Flying Humanoid | | UMA (Ch.06) | |
| 学園七不思議 | Seven School Mysteries | | Maria's legends (Ch.03, Ch.05, Ch.08); supersedes the "Seven Wonders" proposal in work/tl/reports.md | Seven Wonders |
| 七不思議 | Seven Mysteries / Seven School Mysteries | | short form after の or alone | Seven Wonders |
| バスゲット | Bass-ketball | | the misspelt hoop in the Ch.04 gym, same pun as バスゲット部 | |
| 八不思議 | Eight Mysteries | | Maria's Ch.05 callback (seven become eight) | Eight Wonders |
| 金魚すくい部 | Goldfish Scooping Club | | recurring school club (Ch.03-05) | |
| すのこ | duckboard | | wooden slatted boards at the entrance/pool (Ch.00, 06-07) | slatted shoe mat |
| 逆パンダの生態 | The Ecology of the Reverse Panda / Habits of the Reverse Panda | | Ch.02 book title ("The Ecology of the Reverse Panda", parallel to Rock Tuna) vs Ch.07 trivia captions ("~Habits of the Reverse Panda~") — intentional distinction | |
| あゆむを探せ | Where's Ayumu? | | recurring picture book parody (Ch.00, Ch.06) | |
| 学園ロボ３号 | Academy Robo No. 3 | | recurring Ch.07 defense robot gag | |
| 学園巨神ガクエンダー | Academy Titan Gakuender | | Ch.07 giant robot form | |

## Voice decisions from batches
- Mudman's ～ザマス sentence ending -> a posh "darling" tag ("Is that so, darling?"); echo gag ザマスザマスマス ->
  "darling-darling-ling". Set in Chapter03/33 (b061-b064); every later Mudman line follows it.
- School Store clerk (購買部店員): brisk hustler patter ("Step right up!", "Much obliged!", "chop-chop"), お兄さん ->
  "young man". The JP's pseudo-Chinese アル/ネ/謝謝 is NOT carried over: no "aru yo", "Aiya", "xie xie" or
  dropped articles (style reference: no racial caricature). Normalised 2026-12-20 (work/review/clerk.fix.tsv).
- Leftover developer strings (朝ＭＳＧ３, 昼間ＭＳＧｎ) -> "Morning MSG 3", "Daytime MSG n" (kept, never seen in play).

## Decisions from earlier batches
- w0 マッドマン (CharaName 0284) -> Mudman (speaker label only; revisit when its scene is translated).
