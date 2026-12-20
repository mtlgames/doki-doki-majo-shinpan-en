# Notes - Witch trials

Review-agent read of the whole chapter (characters, voices, terms, puns). Glossary spellings win over any name here.


### 1. Plot Summary

`work/synopsis/trial.txt` contains the interactive "Witch Check" minigame reaction scripts (`Trial/0_0.json`–`Trial/9_0.json`), not story cutscenes. All speaker fields are blank; each file groups a suspect's reactions by player action (touch, stroke, look, inspect, blow, smile, body-part focus, and evidence items), ending in a failure line or a mark-discovery climax followed by protagonist 西村アクジ's parenthetical thoughts.

- **`Trial/0_0.json` — まほ:** A timid cheerleader who insists she is not a witch. Presenting a key (she accuses Akuji of stealing it to ambush her, `0010`), a gym-storeroom photo (`0010`), and a photo of a child shatters her composure—she panics and denies the child is her (`0010`: `違います～！その子はまほじゃありません～！！`). The Witch's Mark (`魔女の印`, `000B`) surfaces as she frantically denies being a witch (`0014`).
- **`Trial/1_0.json` — Unnamed occult-fan student:** Uniquely, she *wants* Akuji to prove she is a witch so he stops dismissing her as a mere occult maniac (`000E`), tolerating the check until the mark appears. Evidence—an `お札` talisman she bought (`0011`), a desk magic circle (`0011`), and an occult special-issue book (`0011`, p. 76)—reflects her hobby. When the mark appears (`000B`), she is smugly vindicated (`0014`).
- **`Trial/2_0.json` & `Trial/8_0.json` — れんげどん:** An arcade-obsessed gamer who wants the check finished so she can go play. In `2_0.json`, the Witch's Mark appears (`0014`: `みゅ！？　こ、この印は…！！`, `000B`). `8_0.json` is a shortened variant asking if she is a witch after all (`0065`), omitting the mark reveal and ending only when she tires and leaves (`0014`).
- **`Trial/3_0.json` — Unnamed shrine maiden:** A stern miko who denies hiding anything. Presenting a charm Akuji bought (`0010`), an empty charm she claims she forgot to fill (`0010`), and a secret photo she begs him to hide from others (`0010`) breaks her guard; the mark is uncovered (`0014`, `000B`).
- **`Trial/4_0.json` — Unnamed `ボク` student:** A polite, injured student in a necktie who deflects an article showing someone in the upper-left corner (`0010`) and reacts painfully to an item belonging to Sensei (`0010`), resigning once exposed (`0014`, `000B`).
- **`Trial/5_0.json` — メリィ:** A bloomer-clad admirer of `アクジさま` whose ultra-cutesy act fractures under irritation into hybrid profanity (`0011`: `やめろぉ！　ですぅ。`) and then full foul-mouthed rage (`0011`: `いい加減にしやがれ！`). Three photos—cropped, flattering, and soup-drenched (`0010`)—precede the mark reveal (`0014`, `000B`).
- **`Trial/6_0.json` — 先生:** A flirtatious teacher who enjoys gentle checks and laughs calmly when her true identity is exposed (`0014`, `000B`).
- **`Trial/7_0.json` — Unnamed non-human rival:** A haughty being who despises humans (`0030`), mentions a gentler older sister (`0012`), taunts Akuji about becoming a "good person" (`0014`), and insists she acted for the world—until Akuji uncovers not a Witch's Mark, but a **Holy Mark** (`聖印`, `0014`–`000B`).
- **`Trial/9_0.json` — Tutorial:** `ルル様` teaches her "minion" (`シモベ`, `0173`) the touchscreen/mic controls on a silent dummy target.

---

### 2. Characters Who Appear

- **西村 / アクジ** (called `西村`, `西村さん`, `西村クン`, `アクジさま`, `シモベ`)
  - **Sex:** Male (Trial 3_0 `0010`: `キミという男は`; Trial 5_0 `0010`: `このロリコン野郎…`).
  - **Role:** Protagonist conducting the Witch Checks (appears only via parenthetical inner thoughts at `Trial/0_0.json` `003B` and the `000B` ending lines of `0_0`–`7_0`).
  - **Speech & English device:** Casual, rough young-male register (`～か？`, `～ぞ`, `さっさと～しようぜ？`, `～だな！`). Render as brisk, informal teen-boy monologue ("Not the time to blow on it—just tap it already!", "All right! That's the Holy Mark!").

- **まほ** (`Trial/0_0.json`)
  - **Sex:** Female (wears a cheerleader uniform, `00AF`; witch suspect).
  - **Role:** Cheerleader witch suspect hiding a connection to a child in a photo.
  - **Speech & English device:** Polite, timid `です/ます` throughout, with drawn-out vowels (`～`), stuttering (`や、やめてください～！`), high-pitched yelps (`ひゃあ！`), and cute third-person self-reference (`まほ`, switching to `わたし` only in climax panic at `0014`). Turns chilly-polite when angry (`最低です・・・。`, `汚い手でさわらないでください・・。`).
    - `ひゃあ！` -> "Eek!" / "Kyaa!"
    - Third-person `まほ` -> keep third-person "Maho" sparingly when flustered ("You're making Maho blush..." / "That isn't Maho!"), or use shy, soft-spoken phrasing if house style avoids third-person self-reference.
    - Polite freeze when angry -> crisp, formal disgust ("That is the lowest of the low.", "Get your filthy hands off me.").

- **[Unnamed in `trial.txt` — Trial `1_0.json` suspect]**
  - **Sex:** Female (wears a school skirt, `000F`; insists she is a witch; feminine speech).
  - **Role:** Occult-obsessed classmate who *wants* to be proven a witch.
  - **Speech & English device:** Brash, pushy, tsundere-style feminine casual: `わたし`, calls Akuji `あんた` and `西村`, uses `～わよ`, `～なさいよ`, `～じゃない！`, `～ってば！`, `～かしら`, `んもうっ！`, `このヘンタイ！`.
    - `あんた` / `～なさいよ` -> bossy, impatient tone ("Hey, you—", "Check somewhere else already!", "Geez!").
    - `ヘンタイ` -> "pervert" / "you creep!".

- **れんげどん** (`Trial/2_0.json`, `Trial/8_0.json`)
  - **Sex:** Female (refers to herself as a `ヒロイン` at `2_0.json` `0010`; witch suspect).
  - **Role:** Arcade/RPG-obsessed witch suspect.
  - **Speech & English device:** Quirky blend of third-person self-reference (`れんげどん`), Kyushu/Kagoshima dialect (`～とです`, `～せん`, `～らん`, `ちかれた`), polite-cute endings (`～なのですよー`, `～ですかに？`, hybrid `やめてくれなのですー`), cute vocal tics (`うみゅ`, `みゅ`, `みー`, `み゛ー`, `うにー`, `うにに`, `ほぇ？`), and constant video-game jargon.
    - `れんげどん` -> "Renge-don" (or "ol' Renge" / "Renge" depending on glossary; keep third-person).
    - `～のですよー` / `～とです` / `～ですかに？` -> folksy, sing-song quirkiness with light rhythmic tags or rustic warmth (e.g., ending statements with "y'know~" / "I tell ya~" or whimsical phrasing; avoid heavy caricatured US Southern slang that clashes with gamer lingo).
    - `うみゅ` / `うにー` -> "Umyu" / "Myu?" / "Unii~".

- **[Unnamed in `trial.txt` — Trial `3_0.json` suspect]**
  - **Sex:** Female (wears a shrine maiden's `巫女服`, `000E`; uses `あたし`; witch suspect).
  - **Role:** Stern shrine maiden hiding an empty charm and an embarrassing photo.
  - **Speech & English device:** Crisp, stiff, masculine-leaning/disciplined tomboy register: `あたし` (once `私` at `000F`), katakana `キミ`, clipped endings (`～のか？`, `～だぞ`, `～してくれ`, `やめろ`, `～というのだ？`, `～ではない`, `不覚にも`).
    - `キミ` + `～だぞ` / `～ではない` -> formal, clipped, upright English with minimal contractions ("What do you think you are doing?", "Stop that at once!", "I am no witch.").

- **[Unnamed in `trial.txt` — Trial `4_0.json` suspect]**
  - **Sex:** Not explicitly stated in `trial.txt` (uses katakana `ボク` and wears a necktie at `000D`, yet is subjected to a `魔女` trial and reacts with modest shyness; **translators must verify actual gender from the main script/glossary**).
  - **Role:** Polite, injured student connected to a newspaper/magazine photo and an item of Sensei's.
  - **Speech & English device:** Soft, deferential `です/ます`, `ボク`, calls protagonist `西村さん`, shy laughs (`えへへ`), mild polite rebuke when angry (`幻滅しました`, `見損ないました`, `不愉快です`).
    - `ボク` + `です/ます` -> polite, gentle, slightly boyish-courteous voice ("Please stop, Nishimura-san.", "I'm disappointed in you.").

- **メリィ / メリィたん** (`Trial/5_0.json`)
  - **Sex:** Female (calls herself a `乙女`, `かわいい女の子`, `美少女`, says `お嫁にいけない`, wears `体操服` and `ブルマ`, and accuses Akuji of `幼女趣味` / `ロリコン`).
  - **Role:** Idol-like girl fawning over `アクジさま` who hides an extremely foul-mouthed true temper.
  - **Speech & English device:** **Three-stage register shift**—crucial to preserve:
    1. *Cute act:* Third-person `メリィ` / `メリィたん`, stretched vowels (`～ですぅ`, `～くださぁい`, `アクジさまぁ`), double-polite baby-talk (`～くださいですぅ`), squeaks (`きゃわ！？`, `きゃはっ！`, `あわわっ`, `うきゃ！？`). -> Breathless, sugary, over-the-top cutesy English with elongated vowels ("Staaahp it, Akuji-sama~!", "Merry-tan is super shy~!", "Kyahaha!").
    2. *Cracking facade:* Street-thug swearing with `ですぅ` hastily bolted on (`ふん！　クズが！　ですぅ！`, `さわんじゃねぇ！　ですぅ！`, `ダメだっつてんだろうが！　ですぅ！`). -> Jarring whiplash: harsh profanity instantly undercut by a fake-sweet tag ("Hands off, asshole—teehee~!", "Hmph! Piece of trash—I mean, meany~!", "I said cut it out, dammit—uh, pretty please~!").
    3. *Full mask-off rage:* Drops `ですぅ` entirely; uses `てめぇ`, `オマエ`, `クズが`, `カスが`, `クソが！`, `潰すぞ？`, `なにしてんねや・・！`, `このロリコン野郎`. -> Pure, venomous delinquent profanity ("I'll crush you, you piece of shit.", "Get your filthy hands off me, you creep/lolicon!").

- **先生** (`Trial/6_0.json`)
  - **Sex:** Female (says `女性には優しくしないとダメよ？` at `0056`; witch suspect).
  - **Role:** Seductive, teasing adult female teacher who turns out to be concealing her true identity (`0014`).
  - **Speech & English device:** Sultry, playful mature-woman register: third-person `先生`, calls Akuji `西村クン`, uses `～わ`, `～かしら`, `あらあら`, `うふふ`, breathy `あン・・・`, spaced teasing warnings (`ダ・メ・よ？`, `お・こ・る・わ・よ？`).
    - `先生` -> "Sensei" or "your teacher" ("You wouldn't want to disappoint Sensei, would you?").
    - `あらあら` / `うふふ` / `ダ・メ・よ？` -> purring, teasing adult poise ("My, my...", "Ufufu...", "Nuh-uh, no touching *there*~", "I'm going to get ma-ad~").

- **[Unnamed in `trial.txt` — Trial `7_0.json` suspect]**
  - **Sex:** Female (uses feminine endings `～わよ！`, `～なさい！`, `きゃ！`, and compares herself to her older sister `姉さん` at `0012`).
  - **Role:** Arrogant non-human/angelic antagonist bearing a Holy Mark (`聖印`) who believes her actions are for the world's sake.
  - **Speech & English device:** Lofty, imperious, archaic-leaning disdain (`私`, katakana `キサマ`, `屈辱だ`, `無礼だぞ`, `人間ごときに`, `汚れた人間`, `覚えおけ`, `やめろ`) mixed with occasional sharp feminine slips (`～わよ！`, `なにしてるの？`, `私をバカにしてるの？`).
    - `キサマ` / `人間ごとき` -> imperious, theatrical contempt ("You wretch!", "How dare a mere human lay hands on me!", "What humiliation!").
    - Feminine slips under stress -> slightly cracks her regal composure ("I'm not as soft as my sister, you know!").

- **ルル様** (`Trial/9_0.json`)
  - **Sex:** Not explicitly stated in `trial.txt` (feminine-sounding name and cute endings; verify in main script).
  - **Role:** Self-important supernatural mentor who runs the Witch Check tutorial and treats Akuji as her servant (`シモベ`).
  - **Speech & English device:** Grandiose overlord diction (`ルル様`, `ありがたい教え`, `ほれ、シモベよ、～みるがいい`) collided with bouncy cute-polite endings (`～のですよー`, `～ですよー`, `なにしてるですかー`, `そうですそうです`).
    - `ルル様` + `シモベ` + `～のですよー` -> pompous bossiness delivered in a chirpy, whimsical voice ("Behold, minion—Lady Lulu's gracious lesson is over, you hear~!", "Now, now, minion, what do you think you're doing~?").

- **[Silent tutorial target]** (`Trial/9_0.json`, lines 1599–1623): Non-speaking practice dummy reacting only with punctuation (`・・・。`, `・・・！`, `・・・？`).

---

### 3. Recurring Terms, Items, Nicknames, and Wordplay

- **Core trial & UI terms**
  - `魔女の印` -> **Witch's Mark** (the hidden mark Akuji searches for in Trials `0_0`–`6_0`; `000B`).
  - `魔女の証` -> **Proof of a Witch** / **Witch's Mark** (`Trial/2_0.json` `000F`; Renge-don's phrasing for the mark).
  - `聖印` -> **Holy Mark** (or **Sacred Mark**; critical twist in `Trial/7_0.json` `000B`, replacing `魔女の印`).
  - `善人` -> **"good person"** / **goody-two-shoes** (`Trial/7_0.json` `0014`: antagonist's threat/taunt to Akuji).
  - `手のアイコン` / `触る` / `なでる` -> **Hand icon** / **Touch** (single tap) / **Stroke** (or **Rub**; slide continuously) (`Trial/9_0.json`).
  - `瞳アイコン` / `見る` / `調べる` -> **Eye icon** / **Look** (single tap) / **Inspect** (or **Examine**; slide) (`Trial/9_0.json`).
  - `口のアイコン` / `息を吹きかける` -> **Mouth icon** / **Blow** (`Trial/9_0.json`).
  - `スマイルアイコン` / `アイテムアイコン` -> **Smile icon** / **Item icon** (`Trial/9_0.json`).
  - `シモベ` -> **minion** (or **servant**; Lulu-sama's nickname for Akuji, `Trial/9_0.json` `0173`).

- **Locations, outfits & evidence items**
  - `体育倉庫` -> **gym storeroom** (evidence photo in `Trial/0_0.json` `0010`).
  - `チアガール` -> **cheerleader** (`Trial/0_0.json` `00AF`).
  - `お札` -> **paper talisman** / **ofuda** (distinct from `おまもり`; `Trial/1_0.json` `000F`, `0011`).
  - `魔法陣` / `魔方陣` -> **magic circle** (`Trial/1_0.json` `0011` uses both spellings; translate consistently).
  - `オカルトマニア` -> **occult nut** / **occult maniac** (`Trial/1_0.json` `000E`).
  - `ゲーセン` -> **arcade** (`Trial/2_0.json` `000F`).
  - `巫女服` -> **shrine maiden outfit** / **miko outfit** (`Trial/3_0.json` `000E`).
  - `おまもり` -> **shrine charm** / **omamori** (evidence in `Trial/3_0.json` `0010`, including an empty one missing its `中身` / inner slip).
  - `体操服` / `ブルマ` -> **gym uniform** / **bloomers** (`Trial/5_0.json` `0011`).
  - `汁まみれ` -> **drenched in soup/broth** (embarrassing third photo in `Trial/5_0.json` `0010`; check main script for the exact liquid).

- **Jokes, slang & wordplay (puns / creative renderings flagged)**
  - `ブレス攻撃` (`Trial/2_0.json` `000F`, `8_0.json` `000F`) -> **breath attack** — **[PUN / CREATIVE RENDERING]** Renge-don frames the DS microphone blowing mechanic as an RPG dragon's "breath attack" (`ブレス攻撃の耐性がない` = "no resistance to breath attacks"). Keep the RPG term so the double meaning lands cleanly.
  - Renge-don's gaming-metaphor running gag (`2_0.json` / `8_0.json`): `十字ボタン` -> **D-pad**; `Ｂボタン連打` -> **mashing the B button**; `ヒロインがエンカウント` -> **wild heroine encounter**; `攻略法` -> **walkthrough / strategy guide**; `ゲージが溜まってきた` -> **my gauge is filling up**; `隠しキャラ` -> **secret character**; `魔法使いに転職` -> **class-change to Mage**; `レアアイテムはドロップせん` -> **won't drop a rare item**; `宿屋` -> **inn**; `ラスボス` -> **final boss**; `ザコ敵以下` -> **worse than a trash mob**; `コマンド表` -> **move list / command list**; `残機数ゼロ` -> **zero lives left**. Keep authentic retro-RPG/arcade terminology throughout.
  - `体操服・・・萌えってやつですかぁ？` (`Trial/5_0.json` `002E`) -> **"Gym uniforms... is that what they call *moe*?"** — otaku slang; keep "moe" or localize per glossary.
  - `ドブ臭ぇ` (`Trial/5_0.json` `0012`) -> **"Smells like a damn sewer..."** — Merry's enraged reaction to Akuji blowing on her.
  - `このロリコン野郎` / `幼女趣味` (`Trial/5_0.json` `0010`, `0011`) -> **"you lolicon creep"** / **"into little girls"** — jarring contrast with Merry's idol act; match project rating/tone policy.

---

### 4. Pitfalls Translators Could Get Wrong Without Context

- **Unmarked speaker switches (Akuji's internal monologue):** Because every `speaker` field is blank, lines wrapped in Japanese parentheses `（…）` are **Akuji's thoughts, not the suspect's**—specifically `Trial/0_0.json` `003B` (`（さすがにやりすぎたか・・　少しむっとしている気がするな・・）` buried mid-file) and the final two `000B` lines of Trials `0_0`–`7_0`.
- **Merry's split persona (`Trial/5_0.json`) is one character:** Translators receiving only lines 1161–1236 will see sudden yakuza-tier profanity (`カスが！`, `潰すぞ？`), either with `ですぅ` tacked on or completely raw. This is NOT another character—it is Merry losing her temper and dropping her fake cutesy idol act, then snapping back to `メリィ` when calmer or exposed (`0014`).
- **Trial `1_0.json`'s suspect *wants* to be proven a witch:** She is not being sarcastic when she tells Akuji to keep checking or endures being touched (`002E`: `わたしが魔女って証明できるならがまんするわ・・・.`). She genuinely believes she is a witch and celebrates when the mark appears (`0014`).
- **Trial `6_0.json` (`先生`) is actively flirting:** Unlike the defensive suspects, Sensei enjoys gentle touches and openly teases Akuji (`もっと触ってもいいのよ・・？`, `責任・・・取ってくれるわね？`), only scolding him when he is rough or rude. Her climax line (`0014`) calmly acknowledges her true identity is out.
- **Trial `7_0.json` is NOT a witch:** Do not translate `聖印` (`000B`) as "Witch's Mark." She is a non-human/angelic rival who considers humans filthy (`0030`, `0011`) and has a **Holy Mark**.
- **Trial `4_0.json`'s gender & injury:** `trial.txt` shows `ボク` + necktie + `魔女` check, without stating sex directly; verify against the main script/glossary before choosing gendered terms. Also note references to `キズ`/`傷` (`000F`, `0021`) mean an existing physical wound/scar that hurts when Akuji touches it.
- **`Trial/8_0.json` is an intentional shortened variant of `Trial/2_0.json`:** Keep Renge-don's recurring lines translated identically between `2_0.json` and `8_0.json`, and do not assume `8_0.json` is truncated by mistake (it intentionally lacks the mark reveal).
- **Interactive action context:** Isolated lines like "Why are you smiling?", "Stop blowing on me!", "Where are you looking?", or "Give that back!" correspond directly to the DS minigame actions (Touch, Stroke, Look, Inspect, Blow into mic, Smile face, and presenting Evidence items). Several item-reaction blocks repeat identical Japanese lines (e.g., paired lines throughout `1_0.json` `0011` and tripled blocks in `0_0.json` `0012`/`0011`); keep identical lines consistent.
- **Japanese source typos & control tags to preserve:**
  - `Trial/0_0.json` `0038`: `見ないでくだい～！` = `見ないでください～！`
  - `Trial/0_0.json` `0085`: `調べたりしも` = `調べたりしても`
  - `Trial/4_0.json` `0011`: `ないもないです！` = `なにもないです！`
  - `Trial/5_0.json` `0011`: `みつめなでくださいですぅ。` = `みつめないでくださいですぅ。`
  - `Trial/6_0.json` `0018`: `がっがりだわ。` = `がっかりだわ。`
  - `Trial/9_0.json` `0103`, `0105`: preserve the `{icon1}{icon0}` inline icon control tags.
