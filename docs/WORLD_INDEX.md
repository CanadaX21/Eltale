# The world's index: every room and character

[Documentation](README.md) · World and combat data

Every room of the 36 maps with what is placed in it, then every character by name. [WORLD.md](WORLD.md) explains the
words and the numbers used here, and how the story opens the way. `tools/world.py docs` writes these tables from the
build.

In the room tables:
- **Doors to** lists the room's doors in their order, door 0 first, by the room each leads to. *Needs* and *refuses*
  name the item a door tests.
- **Connected from step N** is the story step ([WORLD.md](WORLD.md#the-order-this-makes)) at which a chain of doors
  first leads there. A room without such a note is connected from the start, or is one that no chain leads to, which is
  said.
- **No way back to the start**: once Brian is there, no chain of doors leads out again
  ([WORLD.md](WORLD.md#the-order-this-makes)).
- **Walls part its doors: {0, 3} {1}**: inside the room, doors 0 and 3 are in one part and door 1 in another, with no
  way between the parts. The numbers are the doors' places in the list.
- **Random fights, monster set N**: fights can start in the room, with monsters of that set
  (`assets/actors/monsters/shared/set_N/`).
- **Saves as**: an inn, and the name a save made there is listed under.

**On this page:** [The rooms](#the-rooms), by map: [0](#map-0) [1](#map-1) [2](#map-2) [3](#map-3) [4](#map-4)
[5](#map-5) [6](#map-6) [7](#map-7) [8](#map-8) [9](#map-9) [10](#map-10) [11](#map-11) [12](#map-12) [13](#map-13)
[14](#map-14) [15](#map-15) [16](#map-16) [17](#map-17) [18](#map-18) [19](#map-19) [20](#map-20) [21](#map-21)
[22](#map-22) [23](#map-23) [24](#map-24) [25](#map-25) [26](#map-26) [27](#map-27) [28](#map-28) [29](#map-29)
[30](#map-30) [31](#map-31) [32](#map-32) [33](#map-33) [34](#map-34) [35](#map-35) · [The characters](#the-characters)

## The rooms

### Map 0

<!-- world.py: map 0 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | インパネス / Melrode | エドガー / Edgar; カイン / Kain; サンドラ / Sandra; アマンダ / Amanda; フランク / Frank; ビリー / Billy; トッド / Todd; ピート / Pete; ラルフ / Ralph; ヒツジ / Sheep; ヒツジ / Sheep |  | 1 | 15.0, 15.1, 15.12, 15.2, 15.4, 15.11, 15.3, 15.5, 2.0, 0.1 |  |
| 1 | インパネス / Melrode | ウマ / Horse |  | 1 | 0.0, 13.0 |  |
| 2 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.0 | connected from step 8; no way back to the start |
| 3 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.8 | connected from step 8; no way back to the start; 9 signs |
| 4 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.8 | no working door leads here |
<!-- end -->

### Map 1

<!-- world.py: map 1 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ダーラム / Dondoran | ルペス / Rufus; ラピス / Katherin; アレナ / Elena |  | 1 | 14.0, 16.7, 16.4, 16.13, 16.14, 16.0, 16.6, 16.3, 16.1, 16.2, 2.0 |  |
<!-- end -->

### Map 2

<!-- world.py: map 2 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ホーリープレイン / Holy Plains |  |  | 2 | 0.0, 1.0, 31.0, 16.5, 16.21 | random fights, monster set 0; 2 signs |
<!-- end -->

### Map 3

<!-- world.py: map 3 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ダーラムフラット / Dondoran Flats |  |  | 3 | 31.0, 32.0, 16.15, 3.1 | random fights, monster set 1; connected from step 1; 2 signs |
| 1 | [a ferry landing], ダーラムフラット / Dondoran Flats | モラーグ / Morague |  |  | 25.5, 3.0 | connected from step 1 |
<!-- end -->

### Map 4

<!-- world.py: map 4 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ララプール / Larapool | レオーネ / Leonitis; ラソーレ / Russel; イリス / Ellis |  |  | 17.0, 18.4, 18.0, 18.1, 18.2, 18.3, 5.0 | connected from step 1 |
| 1 | ララプール / Larapool |  |  |  | 17.1, 17.1, 26.0 (never triggers), 17.7 (needs `ITEM_WIND_JADE`) | connected from step 1; walls part its doors: {0, 3} {1} |
| 2 | ララプール / Larapool |  |  | 3 | 17.1, 17.1, 26.0, 17.7 | connected from step 2 |
<!-- end -->

### Map 5

<!-- world.py: map 5 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ウエストアングルス / West Carmagh |  |  | 3 | 4.0, 33.0 (needs `ITEM_WIND_JADE`), 27.0, 18.5, 18.6, 18.7, 5.1 | random fights, monster set 0; connected from step 1; 3 signs |
| 1 | [a ferry landing], ウエストアングルス / West Carmagh | モラーグ / Morague |  |  | 25.8 (needs `ITEM_WATER_JEWEL`), 5.0 | connected from step 1 |
<!-- end -->

### Map 6

<!-- world.py: map 6 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ハリエル / Normoon | リョッキ / Rick; ケビン / Kevin; オクト / Oscar |  | 3 | 27.0, 33.0, 20.1, 20.11, 20.5, 20.2, 20.0, 19.3, 19.2 | connected from step 1; 2 signs |
<!-- end -->

### Map 7

<!-- world.py: map 7 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | リディーンサバーブ / East Limelin |  |  | 4 | 8.0, 28.0, 22.22, 22.23, 7.1 | random fights, monster set 2; connected from step 3; 1 sign |
| 1 | [a ferry landing], リディーンサバーブ / East Limelin | モラーグ / Morague |  |  | 25.9, 7.0 | connected from step 3 |
<!-- end -->

### Map 8

<!-- world.py: map 8 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | リディーン / Limelin | ニックス / Nick; ジェイド / Jade; シェルタ / Sheldon; エル / Elgin; ルビ / Roy |  | 4 | 7.0, 8.1, 22.2, 22.14, 22.20, 22.21, 22.4, 22.6, 22.8, 22.10, 22.12, 22.0 | connected from step 3 |
| 1 | リディーン / Limelin |  |  | 1 | 8.0, 21.0 | connected from step 3 |
<!-- end -->

### Map 9

<!-- world.py: map 9 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ディンガム砂漠 / Dindom Dries |  | Replica Doll | 6 | 28.0, 27.0 (needs `ITEM_FIRE_RUBY`), 29.0, 23.5, 23.0, 23.19, 23.20, 10.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0 | random fights, monster set 3; connected from step 4 |
<!-- end -->

### Map 10

<!-- world.py: map 10 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | シェルウッド / Shamwood |  |  | 2 | 24.1, 9.0 | connected from step 4 |
| 1 | シェルウッド / Shamwood |  |  | 2 | 24.2, 24.2, 24.0 | connected from step 4 |
<!-- end -->

### Map 11

<!-- world.py: map 11 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ブラニック / Brannoch |  |  |  | 23.8, 23.14, 23.6, 23.7, 23.15, 23.16, 11.1, 11.2 | connected from step 5; 3 signs |
| 1 | ブラニックの城 / Brannoch Castle |  |  | 1 | 30.0, 11.0 | random fights, monster set 3; connected from step 5; 1 sign |
| 2 | ヴェラグーンムーア / Baragoon Moor |  |  | 4 | 11.0, 29.0, 23.22 | random fights, monster set 3; connected from step 5 |
| 3 | ブラニックの城 / Brannoch Castle |  |  |  | 30.6, 11.4 | connected from step 7; no way back to the start |
| 4 | ブラニックの城 / Brannoch Castle | シャノン / Shannon (gives Eletale Book) |  |  | 11.3, 11.5, 11.5, 11.6 | connected from step 7; no way back to the start; walls part its doors: {0, 1} {2, 3} |
| 5 | ブラニックの城 / Brannoch Castle |  |  |  | 11.4, 11.4 | connected from step 7; no way back to the start |
| 6 | ブラニックの城 / Brannoch Castle |  |  |  | 11.4, 11.7 | connected from step 7; no way back to the start |
| 7 | ブラニックの城 / Brannoch Castle |  |  |  | 11.6, 0.2 (needs `ITEM_ELETALE_BOOK`) | connected from step 7; no way back to the start |
<!-- end -->

### Map 12

<!-- world.py: map 12 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | アクア島 / Isle of Skye |  |  | 4 | 25.0, 35.0, 12.1 | random fights, monster set 4; connected from step 2 |
| 1 | [the pirate ship's deck, at the Isle of Skye], アクア島 / Isle of Skye |  |  |  | 25.2, 12.0 | connected from step 2 |
| 2 | [the pirate ship's deck, on the lake], レノス湖 / Loch Kilderey | キリアク / Kiliac |  |  | 25.2 | connected from step 2 |
<!-- end -->

### Map 13

<!-- world.py: map 13 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | メルロード精霊院 / Melrode Monastery | アラケル / Marmaduke |  |  | 0.1, 13.7, 13.9, 13.8 |  |
| 1 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.9 |  |
| 2 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.9 |  |
| 3 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.9 |  |
| 4 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.9 |  |
| 5 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.9 |  |
| 6 | メルロード精霊院 / Melrode Monastery | ヴェネル / Fergus |  |  | 13.9 |  |
| 7 | メルロード精霊院 / Melrode Monastery | プルーデ / Pat (gives Mint Leaves) | Fresh Bread |  | 13.0 |  |
| 8 | メルロード精霊院 / Melrode Monastery | セリウス / Cerius |  |  | 13.0 |  |
| 9 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.0, 13.10, 13.1, 13.2, 13.6, 13.3, 13.4, 13.5, 13.12 |  |
| 10 | メルロード精霊院 / Melrode Monastery | アウデン / Auden; コンプタ / Gylmyne | Dew Drop |  | 13.9, 13.11 |  |
| 11 | メルロード精霊院 / Melrode Monastery |  | Fresh Bread, Fresh Bread |  | 13.10 | 1 sign |
| 12 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.9, 13.15 |  |
| 13 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.15, 13.16 | no way in from the start |
| 14 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.15, 13.17 |  |
| 15 | メルロード精霊院 / Melrode Monastery | アッシ / Gelis |  |  | 13.14, 13.12 | 3 signs |
| 16 | メルロード精霊院 / Melrode Monastery |  |  |  | 13.13, 13.14 | no way in from the start |
| 17 | メルロード精霊院 / Melrode Monastery | 精霊王 / Grand Abbot |  |  | 13.14 | a new game starts here |
<!-- end -->

### Map 14

<!-- world.py: map 14 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ダーラム城 / Dondoran Castle | マルモア / Cristole; グラント / Grant; カークス / Hew |  |  | 1.0, 14.1, 14.5, 14.6 |  |
| 1 | ダーラム城 / Dondoran Castle | スコットフォルト / Scottfort; フェルゼン / Felzen |  |  | 14.0, 14.12 (needs `ITEM_EARTH_ORB`), 14.10 |  |
| 2 | ダーラム城 / Dondoran Castle | パサルト / Pasart |  |  | 14.6 |  |
| 3 | ダーラム城 / Dondoran Castle | ギプスン / Gibson |  |  | 14.6 |  |
| 4 | ダーラム城 / Dondoran Castle |  |  |  | 14.6 |  |
| 5 | ダーラム城 / Dondoran Castle |  |  |  | 14.11, 14.9, 14.7, 14.8, 14.0, 14.7 | walls part its doors: {0, 1, 2} {3, 4, 5} |
| 6 | ダーラム城 / Dondoran Castle |  |  |  | 14.3, 14.7, 14.4, 14.0, 14.2, 14.7 | walls part its doors: {0, 1, 2} {3, 4, 5} |
| 7 | ダーラム城 / Dondoran Castle |  |  |  | 14.5, 14.6, 14.5, 14.6, 14.12, 14.15 | walls part its doors: {0, 1, 2, 3} {4, 5} |
| 8 | ダーラム城 / Dondoran Castle |  |  |  | 14.5 |  |
| 9 | ダーラム城 / Dondoran Castle |  |  |  | 14.5, 14.15 (needs `ITEM_WIND_JADE`) | 3 signs |
| 10 | ダーラム城 / Dondoran Castle |  | Fresh Bread, Fresh Bread, Dew Drop |  | 14.1 |  |
| 11 | ダーラム城 / Dondoran Castle | ケイト / Kate |  |  | 14.5, 14.14 |  |
| 12 | ダーラム城 / Dondoran Castle |  | Healing Potion, Replica Doll, Heroes Drink | 1 | 14.1, 14.7 (needs `ITEM_WIND_JADE`) | connected from step 1 |
| 13 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.7 | connected from step 8; no way back to the start |
| 14 | ダーラム城 / Dondoran Castle | フローラ / Flora | Dew Drop, Dew Drop, Fresh Bread |  | 14.11 |  |
| 15 | ダーラム城 / Dondoran Castle |  |  | 1 | 14.7, 14.9 | connected from step 2 |
<!-- end -->

### Map 15

<!-- world.py: map 15 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | インパネス / Melrode |  |  |  | 0.0 |  |
| 1 | インパネス / Melrode | エクセル / Elspet |  |  | 0.0 |  |
| 2 | インパネス / Melrode | ホリー / Holly |  |  | 0.0 |  |
| 3 | インパネス / Melrode |  |  |  | 0.0 |  |
| 4 | インパネス / Melrode | キティ / Katie |  |  | 0.0 |  |
| 5 | インパネスの宿屋 / Melrode Inn | シャノン / Shannon; フォンダ / Agnes (inn) |  |  | 0.0, 15.6 | saves as インパネスの宿屋 |
| 6 | インパネス / Melrode |  |  |  | 15.5, 15.7, 15.8, 15.9, 15.10 |  |
| 7 | インパネス / Melrode |  |  |  | 15.6 |  |
| 8 | インパネス / Melrode |  |  |  | 15.6 |  |
| 9 | インパネス / Melrode | ティム / Tim |  |  | 15.6 |  |
| 10 | インパネス / Melrode |  |  |  | 15.6 |  |
| 11 | インパネス / Melrode | ギャラント / Ingram (gives White Wings) |  |  | 0.0 |  |
| 12 | インパネス / Melrode |  | Fresh Bread |  | 0.0 |  |
| 13 | 浮かぶ精霊院 / Floating Monastery | エポナ / Epona (inn) |  |  | 0.3 | saves as 浮かぶ精霊院; connected from step 8; no way back to the start |
<!-- end -->

### Map 16

<!-- world.py: map 16 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ダーラム / Dondoran |  |  |  | 1.0 |  |
| 1 | ダーラム / Dondoran | クラレ / Claire |  |  | 1.0 |  |
| 2 | ダーラム / Dondoran |  |  |  | 1.0 |  |
| 3 | ダーラム / Dondoran | ペトラ / Annabell |  |  | 1.0 |  |
| 4 | ダーラム / Dondoran | コール / Walter |  |  | 1.0 |  |
| 5 | [a house], ホーリープレイン / Holy Plains | クルクス / Curtis |  |  | 2.0 |  |
| 6 | ダーラム / Dondoran | クレイ / Clay |  |  | 1.0 |  |
| 7 | ダーラムの宿屋 / Dondoran Inn | シャノン / Shannon; グラーバ / Gilbert (inn) |  |  | 1.0, 16.8 | saves as ダーラムの宿屋 |
| 8 | ダーラム / Dondoran |  |  |  | 16.7, 16.9, 16.10, 16.11, 16.12 |  |
| 9 | ダーラム / Dondoran |  |  |  | 16.8 |  |
| 10 | ダーラム / Dondoran | スチーブ / Steve |  |  | 16.8 |  |
| 11 | ダーラム / Dondoran |  |  |  | 16.8 |  |
| 12 | ダーラム / Dondoran |  |  |  | 16.8 |  |
| 13 | ダーラム / Dondoran | マテリア / Davy; ロックス / Rocks; マーブル / Mable (gives Dew Drop); マギー / Maggie (gives Honey Bread) |  |  | 1.0 |  |
| 14 | ダーラム / Dondoran | キスリング / Thom (gives Yellow Wings) |  |  | 1.0 |  |
| 15 | ダーラムフラットの宿屋 / Dondoran Flats Inn | シャノン / Shannon; テルマ / Teruma (inn) |  |  | 3.0, 16.16 | saves as ダーラムフラットの宿屋; connected from step 1 |
| 16 | [a house], ダーラムフラット / Dondoran Flats |  |  |  | 16.15, 16.17, 16.18, 16.19, 16.20 | connected from step 1 |
| 17 | [a house], ダーラムフラット / Dondoran Flats |  |  |  | 16.16 | connected from step 1 |
| 18 | [a house], ダーラムフラット / Dondoran Flats |  |  |  | 16.16 | connected from step 1 |
| 19 | [a house], ダーラムフラット / Dondoran Flats | アーカート / Arkart |  |  | 16.16 | connected from step 1 |
| 20 | [a house], ダーラムフラット / Dondoran Flats |  |  |  | 16.16 | connected from step 1 |
| 21 | [a house], ホーリープレイン / Holy Plains | マルガ / Marion |  | 1 | 2.0 |  |
<!-- end -->

### Map 17

<!-- world.py: map 17 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ララプールの宿屋 / Larapool Inn | シャノン / Shannon; バナバン / Donovan; パブル / Alexandir (inn); ガリータ / Galita (gives Mint Leaves) |  |  | 4.0, 17.6 (refuses `ITEM_WATER_JEWEL`), 17.1 | saves as ララプールの宿屋; connected from step 1 |
| 1 | ララプール / Larapool |  |  |  | 17.0, 4.1, 4.1, 17.2, 17.3, 17.4, 17.5 | connected from step 1 |
| 2 | ララプール / Larapool |  |  |  | 17.1 | connected from step 1 |
| 3 | ララプール / Larapool | ナルチーゾ / Naltese |  |  | 17.1 | connected from step 1 |
| 4 | ララプール / Larapool |  |  |  | 17.1 | connected from step 1 |
| 5 | ララプール / Larapool |  |  |  | 17.1 | connected from step 1 |
| 6 | ララプール / Larapool | レイラ / Leila |  |  | 17.0 | connected from step 1 |
| 7 | 水晶の井戸 / Crystal Well | レイラ / Leila | Silver Amulet |  | 4.2 | connected from step 2 |
<!-- end -->

### Map 18

<!-- world.py: map 18 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ララプール / Larapool | カメリア / Camelia; プリム / Margeret |  |  | 4.0 | connected from step 1 |
| 1 | ララプール / Larapool |  |  |  | 4.0 | connected from step 1 |
| 2 | ララプール / Larapool | オルテン / Olden; ローザ / Rosa |  |  | 4.0 | connected from step 1 |
| 3 | ララプール / Larapool | グリヨン / Glion |  |  | 4.0 | connected from step 1 |
| 4 | ララプール / Larapool | ジーリョ / Jiryo (gives Blue Wings) |  |  | 4.0 | connected from step 1 |
| 5 | [a house], ウエストアングルス / West Carmagh | ロイド / Lloyd; ジェフ / Jeff |  |  | 5.0 | connected from step 1 |
| 6 | ウェストアングルスの宿屋 / West Carmagh Inn | エフネ / Efna (inn) |  |  | 5.0 | saves as ウェストアングルスの宿屋; connected from step 1 |
| 7 | タスクハザードの家 / Cull Hazard Cottage | ドロージェ / Dorothy (inn) |  |  | 5.0 | saves as タスクハザードの家; connected from step 1 |
<!-- end -->

### Map 19

<!-- world.py: map 19 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ハリエル / Normoon |  |  |  | 19.1 (never triggers) | marked for fights, none can start; no working door leads here |
| 1 | ハリエル / Normoon |  |  |  | 6.0 (never triggers) | marked for fights, none can start; no working door leads here |
| 2 | ハリエル / Normoon |  | Fresh Bread, Fresh Bread |  | 6.0 | connected from step 1 |
| 3 | ハリエル / Normoon |  | Fresh Bread, Heroes Drink |  | 6.0 | connected from step 1 |
<!-- end -->

### Map 20

<!-- world.py: map 20 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ハリエル / Normoon | マイス / Micah; バイツェン / Byson |  |  | 6.0 | connected from step 1 |
| 1 | ハリエル / Normoon | ゲルス / Gelus |  |  | 6.0 | connected from step 1 |
| 2 | ハリエル / Normoon | ヘクト / Hector (gives Honey Bread) |  |  | 6.0 | connected from step 1 |
| 3 | ハリエル / Normoon |  |  |  | 6.0 | no working door leads here |
| 4 | ハリエル / Normoon |  |  |  | 6.0 | no working door leads here |
| 5 | ハリエルの宿屋 / Normoon Inn | シャノン / Shannon; ライシャ / Rysha (inn) |  |  | 6.0, 20.6 | saves as ハリエルの宿屋; connected from step 1 |
| 6 | ハリエル / Normoon |  |  |  | 20.5, 20.7, 20.8, 20.9, 20.10 | connected from step 1 |
| 7 | ハリエル / Normoon | リオン / Leonardo |  |  | 20.6 | connected from step 1 |
| 8 | ハリエル / Normoon | ティティ / Tilly |  |  | 20.6 | connected from step 1 |
| 9 | ハリエル / Normoon |  |  |  | 20.6 | connected from step 1 |
| 10 | ハリエル / Normoon |  |  |  | 20.6 | connected from step 1 |
| 11 | ハリエル / Normoon | アネット / Anette (gives Green Wings) |  |  | 6.0 | connected from step 1 |
<!-- end -->

### Map 21

<!-- world.py: map 21 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | リディーン城 / Limelin Castle | イアン / Ian |  | 2 | 8.1, 21.1 | connected from step 3 |
| 1 | リディーン城 / Limelin Castle | ザファ / Zafa; パルー / Balu |  |  | 21.0, 21.2, 21.3, 21.4, 21.6, 21.7, 21.8, 21.9, 21.5, 21.10, 21.11 | connected from step 3 |
| 2 | リディーン城 / Limelin Castle |  | Honey Bread, Healing Potion, Mint Leaves |  | 21.1 | connected from step 3 |
| 3 | リディーン城 / Limelin Castle | ダモン / Damon |  |  | 21.1 | connected from step 3 |
| 4 | リディーン城 / Limelin Castle | ラルド / Jared |  |  | 21.1 | connected from step 3 |
| 5 | リディーン城 / Limelin Castle | ディアナ / Deanna; レンビル / Lenbil; リントン / Linton |  |  | 21.1, 21.12, 21.5, 21.5 | connected from step 3; walls part its doors: {0, 2} {1, 3} |
| 6 | リディーン城 / Limelin Castle | ジンク / Zing |  | 1 | 21.1 | connected from step 3; 3 signs |
| 7 | リディーン城 / Limelin Castle |  |  |  | 21.1 | connected from step 3 |
| 8 | リディーン城 / Limelin Castle |  |  |  | 21.1 | connected from step 3 |
| 9 | リディーン城 / Limelin Castle |  |  |  | 21.1 | connected from step 3 |
| 10 | リディーン城 / Limelin Castle |  |  |  | 21.1 | connected from step 3 |
| 11 | リディーン城 / Limelin Castle | ビリアム / William |  |  | 21.1 | connected from step 3 |
| 12 | リディーン城 / Limelin Castle |  | Healing Potion, Silver Amulet, Siren's Bell |  | 21.5 | connected from step 3 |
<!-- end -->

### Map 22

<!-- world.py: map 22 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | リディーン城 / Limelin |  |  |  | 8.0, 22.1 | connected from step 3 |
| 1 | リディーン城 / Limelin |  |  | 1 | 22.0 | connected from step 3 |
| 2 | リディーン城 / Limelin | ティナ / Tina |  |  | 8.0, 22.3 | connected from step 3 |
| 3 | リディーン城 / Limelin | ドルゴ / Dolgo | Healing Potion, Mint Leaves |  | 22.2 | connected from step 3 |
| 4 | リディーン城 / Limelin | タルコ / Talco |  |  | 8.0, 22.5 | connected from step 3 |
| 5 | リディーン城 / Limelin |  |  |  | 22.4 | connected from step 3 |
| 6 | リディーン城 / Limelin | アンバー / Amber |  |  | 8.0, 22.7 | connected from step 3 |
| 7 | リディーン城 / Limelin |  | Honey Bread |  | 22.6 | connected from step 3 |
| 8 | リディーン城 / Limelin |  |  |  | 8.0, 22.9 | connected from step 3 |
| 9 | リディーン城 / Limelin | イボリー / Elle |  |  | 22.8 | connected from step 3 |
| 10 | リディーン城 / Limelin |  | Dew Drop |  | 8.0, 22.11 | connected from step 3 |
| 11 | リディーン城 / Limelin | オパル / Opal; コラル / Coral |  |  | 22.10 | connected from step 3 |
| 12 | リディーン城 / Limelin |  |  |  | 8.0, 22.13 | connected from step 3 |
| 13 | リディーン城 / Limelin |  |  |  | 22.12 | connected from step 3 |
| 14 | リディーンの宿屋 / Limelin Inn | シャノン / Shannon; クラウン / Canny (inn) |  |  | 8.0, 22.15 | saves as リディーンの宿屋; connected from step 3 |
| 15 | リディーン城 / Limelin |  |  |  | 22.14, 22.16, 22.17, 22.18, 22.19 | connected from step 3 |
| 16 | リディーン城 / Limelin |  |  |  | 22.15 | connected from step 3 |
| 17 | リディーン城 / Limelin |  |  |  | 22.15 | connected from step 3 |
| 18 | リディーン城 / Limelin |  |  |  | 22.15 | connected from step 3 |
| 19 | リディーン城 / Limelin |  |  |  | 22.15 | connected from step 3 |
| 20 | リディーン城 / Limelin | ディオ / Dio; ローチ / Roach; シンディ / Cindy; レット / Rhett (gives Heroes Drink) |  |  | 8.0 | connected from step 3 |
| 21 | リディーン城 / Limelin | リング / Ring (gives Red Wings) |  |  | 8.0 | connected from step 3 |
| 22 | リディーンサバーブの船着き場 / Limelin Wharf | バスチオン / Sabastian (inn) |  |  | 7.0 | saves as リディーンサバーブの船着き場; connected from step 3 |
| 23 | [a house], リディーンサバーブ / East Limelin |  |  | 2 | 7.0 | connected from step 3 |
| 24 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.2, 22.25 | connected from step 8; no way back to the start; in no region list |
| 25 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 22.24 | connected from step 8; no way back to the start; in no region list |
<!-- end -->

### Map 23

<!-- world.py: map 23 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | グリノスの宿屋 / Greenoch Inn | シャノン / Shannon; ダーザ / Edward (inn) |  |  | 9.0, 23.1 | saves as グリノスの宿屋; connected from step 4 |
| 1 | グリノス / Greenoch |  |  |  | 23.0, 23.2, 23.3, 23.4 | connected from step 4 |
| 2 | グリノス / Greenoch | ゾンネ / Zonne |  |  | 23.1 | connected from step 4 |
| 3 | グリノス / Greenoch |  |  |  | 23.1 | connected from step 4 |
| 4 | グリノス / Greenoch |  |  |  | 23.1 | connected from step 4 |
| 5 | グリノス / Greenoch | ブロンズ / Bronze (gives Healing Potion) |  |  | 9.0 | connected from step 4 |
| 6 | ブラニック / Brannoch | リューレ / Ryure; ベンチー / Janat |  |  | 11.0 | connected from step 5 |
| 7 | ブラニック / Brannoch |  |  |  | 11.0 | connected from step 5 |
| 8 | ブラニックの宿屋 / Brannoch Inn | シャノン / Shannon; ブフ / Stewart (inn) |  |  | 11.0, 23.9 | saves as ブラニックの宿屋; connected from step 5 |
| 9 | ブラニック / Brannoch |  |  |  | 23.8, 23.10, 23.11, 23.12, 23.13 | connected from step 5 |
| 10 | ブラニック / Brannoch |  |  |  | 23.9 | connected from step 5 |
| 11 | ブラニック / Brannoch | コルレス / Kolles |  |  | 23.9 | connected from step 5 |
| 12 | ブラニック / Brannoch |  |  |  | 23.9 | connected from step 5 |
| 13 | ブラニック / Brannoch |  |  |  | 23.9 | connected from step 5 |
| 14 | ブラニック / Brannoch | トーム / Tom (gives Black Wings) |  |  | 11.0 | connected from step 5 |
| 15 | ブラニック / Brannoch | テンペラ / Tinvel; ヒッツエ / Hersh |  |  | 11.0, 23.17 | connected from step 5 |
| 16 | ブラニック / Brannoch | ヴェルク / Vilgue |  |  | 11.0, 23.18 | connected from step 5 |
| 17 | ブラニック / Brannoch | バレンヌ / Valens; アンチュ / Andrew |  |  | 23.15 | connected from step 5 |
| 18 | ブラニック / Brannoch | ソロデイ / Roddy; ファッケル / Morris (gives Heroes Drink) |  |  | 23.16 | connected from step 5 |
| 19 | ディンガム砂漠の家 / Dindom Dries Hut | ギャリソン / Gelson (inn) |  | 1 | 9.0 | saves as ディンガム砂漠の家; connected from step 4 |
| 20 | [a house], ディンガム砂漠 / Dindom Dries | ウォルト / Walt |  |  | 9.0, 23.21 | connected from step 4 |
| 21 | [a house], ディンガム砂漠 / Dindom Dries |  | Giant's Shoes |  | 23.20 | connected from step 4 |
| 22 | ヴェラグーンムーアの家 / Baragoon Moor House | パシオン / Bation (inn) |  |  | 11.2, 23.23 | saves as ヴェラグーンムーアの家; connected from step 5 |
| 23 | [a house], ヴェラグーンムーア / Baragoon Moor |  |  | 1 | 23.22, 23.24, 23.25 | connected from step 5 |
| 24 | [a house], ヴェラグーンムーア / Baragoon Moor |  | Spirit Light, Silver Amulet, Giant's Shoes |  | 23.23 | connected from step 5 |
| 25 | [a house], ヴェラグーンムーア / Baragoon Moor |  | Dragon's Potion, Replica Doll, Siren's Bell |  | 23.23 | connected from step 5 |
<!-- end -->

### Map 24

<!-- world.py: map 24 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | シェルウッド / Shamwood | ラルヴァ / Lavaar | Golden Amulet | 4 | 10.1 | connected from step 4 |
| 1 | シェルウッド / Shamwood |  |  |  | 10.0, 24.2 | connected from step 4 |
| 2 | シェルウッド / Shamwood |  | Silent Flute, Dragon's Potion, Siren's Bell, Spirit Light, Replica Doll, Healing Potion, Giant's Shoes, Dew Drop, Silver Amulet | 2 | 24.1, 10.1, 10.1 | connected from step 4 |
<!-- end -->

### Map 25

<!-- world.py: map 25 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | [Colleen's house], アクア島 / Isle of Skye | コロン / Colleen; キリアク / Kiliac |  |  | 12.0, 25.1 (needs `ITEM_WATER_JEWEL`) | connected from step 2 |
| 1 | [Colleen's house, back room], アクア島 / Isle of Skye |  |  | 1 | 25.0, 26.4 | connected from step 3 |
| 2 | [the pirate ship, below deck], レノス湖 / Loch Kilderey |  |  |  | 12.1, 25.3, 12.2, 25.3 | connected from step 2; walls part its doors: {0, 1} {2, 3} |
| 3 | 海賊船 / Pirate Ship | ビヨルン / Boren (inn) |  |  | 25.2, 25.4 | saves as 海賊船; connected from step 2 |
| 4 | [the pirate ship, inner cabin], レノス湖 / Loch Kilderey | マッカラン / Macren | Dragon's Potion | 1 | 25.3 | connected from step 2 |
| 5 | [ferry cabin, to West Carmagh], レノス湖 / Loch Kilderey |  |  |  | 5.1 | connected from step 1 |
| 6 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.4, 25.7 | connected from step 8; no way back to the start |
| 7 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 25.6, 34.9 | connected from step 8; no way back to the start |
| 8 | [ferry cabin, to East Limelin], レノス湖 / Loch Kilderey |  |  |  | 7.1 | connected from step 3 |
| 9 | [ferry cabin, to Dondoran Flats], レノス湖 / Loch Kilderey |  |  | 1 | 3.1 | connected from step 3 |
<!-- end -->

### Map 26

<!-- world.py: map 26 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ブルーケイプ / Blue Cave |  | Dew Drop, Healing Potion, Heroes Drink, Healing Potion, Mint Leaves | 6 | 4.2, 32.0 (needs `ITEM_WATER_JEWEL`), 26.1, 26.1 (never triggers), 26.1 (never triggers), 26.1, 26.1, 26.1, 26.2 | random fights, monster set 2; connected from step 2; walls part its doors: {0, 1, 2} {5, 6} {7, 8} |
| 1 | ブルーケイプ / Blue Cave |  |  |  | 26.0, 26.0 (never triggers), 26.0 (never triggers), 26.0, 26.0, 26.0 | connected from step 2; walls part its doors: {0, 3} {4, 5} |
| 2 | クリスタルバレー / Crystal Valley |  |  | 1 | 26.0, 26.3, 4.0 (needs `ITEM_WATER_JEWEL`) | connected from step 2 |
| 3 | エポナの家 / Epona's Cottage | エポナ / Epona; チャッピー / Chappy (inn) |  |  | 26.2, 26.4 | saves as エポナの家; connected from step 2 |
| 4 | ブルーケイプ / Blue Cave |  |  |  | 26.3, 12.2 (refuses `ITEM_WATER_JEWEL`), 25.1 (needs `ITEM_WATER_JEWEL`) | connected from step 2 |
<!-- end -->

### Map 27

<!-- world.py: map 27 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | タスクハザード / Cull Hazard |  | Healing Potion, Heroes Drink, Honey Bread, Healing Potion, Silent Flute | 2 | 5.0, 6.0, 9.0 (needs `ITEM_FIRE_RUBY`) | random fights, monster set 2; connected from step 1 |
<!-- end -->

### Map 28

<!-- world.py: map 28 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ヴェラグーントンネル / Baragoon Tunnel |  | Healing Potion, Heroes Drink, Healing Potion, Replica Doll, Dew Drop, Silver Amulet, Healing Potion | 5 | 7.0, 9.0 | boss 3, Sylph; random fights, monster set 4; connected from step 3; 1 sign |
<!-- end -->

### Map 29

<!-- world.py: map 29 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ボイルドホール / Boil Hole |  | Spirit Light, Healing Potion, Giant's Shoes, Replica Doll, Dragon's Potion | 2 | 9.0, 11.2 | boss 4, Fargo; random fights, monster set 3; connected from step 4 |
<!-- end -->

### Map 30

<!-- world.py: map 30 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ブラニック城 / Brannoch Castle |  |  |  | 11.1, 30.7 | random fights, monster set 3; connected from step 5 |
| 1 | ブラニック城 / Brannoch Castle |  | Dragon's Potion |  | 30.7, 30.8, 30.9 | random fights, monster set 3; connected from step 5 |
| 2 | ブラニック城 / Brannoch Castle |  |  |  | 30.9, 30.10 | random fights, monster set 3; connected from step 5 |
| 3 | ブラニック城 / Brannoch Castle |  |  |  | 30.10, 30.12 | random fights, monster set 3; connected from step 6 |
| 4 | ブラニック城 / Brannoch Castle |  | Mint Leaves |  | 30.12, 30.15, 30.13 | random fights, monster set 3; connected from step 6 |
| 5 | ブラニック城 / Brannoch Castle |  |  |  | 30.13, 30.14 | random fights, monster set 3; connected from step 6; no way back to the start |
| 6 | ブラニック城 / Brannoch Castle |  |  |  | 11.3 | connected from step 7; no way back to the start |
| 7 | ブラニック城 / Brannoch Castle |  |  |  | 30.0, 30.1 | connected from step 5 |
| 8 | ブラニック城 / Brannoch Castle |  |  | 1 | 30.1 | connected from step 5 |
| 9 | ブラニック城 / Brannoch Castle |  |  |  | 30.1, 30.2 | connected from step 5 |
| 10 | ブラニック城 / Brannoch Castle |  |  |  | 30.3, 30.2 | boss 5, Guilty; connected from step 5 |
| 11 | ブラニック城 / Brannoch Castle |  |  |  | 30.2 (never triggers), 30.3 | no working door leads here |
| 12 | ブラニック城 / Brannoch Castle |  | Healing Potion, Heroes Drink |  | 30.3, 30.4 | connected from step 6 |
| 13 | ブラニック城 / Brannoch Castle | シャノン / Shannon; バート / Bart | Spirit Light, Golden Amulet |  | 30.5 | connected from step 6; no way back to the start |
| 14 | ブラニック城 / Brannoch Castle |  |  |  | 30.6 | boss 6, Beigis; connected from step 6; no way back to the start |
| 15 | ブラニック城 / Brannoch Castle | リオン / Leonardo (inn) | Dragon's Potion, Siren's Bell, Spirit Light, Silver Amulet, Healing Potion | 1 | 30.4 | saves as ブラニック城; connected from step 6 |
<!-- end -->

### Map 31

<!-- world.py: map 31 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ジャンバットの森 / Connor Forest |  | Dew Drop | 4 | 2.0, 3.0 (needs `ITEM_EARTH_ORB`), 31.2, 31.1 | random fights, monster set 1; 3 signs |
| 1 | ジャンバットの砦 / Connor Fortress |  | Honey Bread, Mint Leaves |  | 31.0 | boss 0, Solvaring |
| 2 | ジャンバットの森 / Connor Forest |  | Giant's Shoes | 1 | 31.0 |  |
<!-- end -->

### Map 32

<!-- world.py: map 32 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | グレンゴーの森 / Glencoe Forest |  |  | 6 | 3.0, 26.0 (needs `ITEM_WATER_JEWEL`), 32.1 | random fights, monster set 1; connected from step 1 |
| 1 | グレンゴーの森 / Glencoe Forest | ベルダ / Kelly | Silent Flute |  | 32.0, 32.2 | connected from step 1 |
| 2 | グレンゴーの森 / Glencoe Forest |  |  |  | 32.1 | connected from step 1 |
<!-- end -->

### Map 33

<!-- world.py: map 33 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | ウィンドワードの森 / Windward Forest |  | Healing Potion | 3 | 6.0, 5.0 (needs `ITEM_WIND_JADE`), 33.1 | boss 1, Zelse; random fights, monster set 4; connected from step 1; 1 sign |
| 1 | ウィンドワードの森 / Windward Forest |  |  | 1 | 33.0, 33.2 | connected from step 1 |
| 2 | ウィンドワードの森 / Windward Forest |  | Honey Bread |  | 33.1 | connected from step 1 |
<!-- end -->

### Map 34

<!-- world.py: map 34 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.6 | random fights, monster set 5; connected from step 8; no way back to the start |
| 1 | 浮かぶ精霊院 / The World of Mammon | シャノン / Shannon |  |  |  | only past the last boss, whose defeat starts the ending |
| 2 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.0, 34.5 | random fights, monster set 5; connected from step 8; no way back to the start |
| 3 | 浮かぶ精霊院 / The World of Mammon | シャノン / Shannon (gives Dark Gaol Key) |  |  | 25.7, 34.10 (needs `ITEM_DARK_GAOL_KEY`) | connected from step 8; no way back to the start |
| 4 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 22.24 | random fights, monster set 5; connected from step 8; no way back to the start |
| 5 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 25.6 | random fights, monster set 5; connected from step 8; no way back to the start |
| 6 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 14.13 | marked for fights, none can start; connected from step 8; no way back to the start |
| 7 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.4 | random fights, monster set 5; connected from step 8; no way back to the start |
| 8 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.7, 34.3 | random fights, monster set 5; connected from step 8; no way back to the start |
| 9 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 15.13 | marked for fights, none can start; connected from step 8; no way back to the start |
| 10 | 浮かぶ精霊院 / The World of Mammon |  |  |  | 34.1 | boss 7, Mammon; connected from step 9; no way back to the start |
<!-- end -->

### Map 35

<!-- world.py: map 35 -->
| Room | Where | Characters | Chests | Spirits | Doors to | Notes |
|---|---|---|---|---|---|---|
| 0 | アクア島 / Isle of Skye |  |  |  | 12.0 | boss 2, Nepty; connected from step 2 |
<!-- end -->

## The characters

By name, in the order of the maps. The name is the one the message window shows. *Other words after boss N* means that
the character says something else once that boss is beaten.

<!-- world.py: characters -->
| Name | In English | Placed in | What talking does |
|---|---|---|---|
| エドガー | Edgar | 0.0 | speaks |
| カイン | Kain | 0.0 | speaks |
| サンドラ | Sandra | 0.0 | speaks |
| アマンダ | Amanda | 0.0 | speaks |
| フランク | Frank | 0.0 | speaks |
| ビリー | Billy | 0.0 | speaks |
| トッド | Todd | 0.0 | speaks |
| ピート | Pete | 0.0 | speaks |
| ラルフ | Ralph | 0.0 | speaks |
| ヒツジ | Sheep | 0.0, 0.0 | speaks |
| ウマ | Horse | 0.1 | speaks |
| ルペス | Rufus | 1.0 | other words after boss 0 |
| ラピス | Katherin | 1.0 | speaks |
| アレナ | Elena | 1.0 | other words after boss 0 |
| モラーグ | Morague | 3.1, 5.1, 7.1 | other words after boss 2; speaks |
| レオーネ | Leonitis | 4.0 | speaks |
| ラソーレ | Russel | 4.0 | speaks |
| イリス | Ellis | 4.0 | speaks |
| リョッキ | Rick | 6.0 | other words after boss 1 |
| ケビン | Kevin | 6.0 | other words after boss 1 |
| オクト | Oscar | 6.0 | other words after boss 1 |
| ニックス | Nick | 8.0 | speaks |
| ジェイド | Jade | 8.0 | other words after boss 3 |
| シェルタ | Sheldon | 8.0 | other words after boss 4 |
| エル | Elgin | 8.0 | other words after boss 4 |
| ルビ | Roy | 8.0 | other words after boss 4 |
| シャノン | Shannon | 11.4, 15.5, 16.7, 16.15, 17.0, 20.5, 22.14, 23.0, 23.8, 30.13, 34.3, 34.1 | gives Eletale Book; other words after boss 0; speaks; other words after boss 2; other words after boss 1; gives Dark Gaol Key |
| キリアク | Kiliac | 12.2, 25.0 | speaks; other words after boss 2 |
| アウデン | Auden | 13.10 | speaks |
| コンプタ | Gylmyne | 13.10 | speaks |
| アラケル | Marmaduke | 13.0 | speaks |
| プルーデ | Pat | 13.7 | gives Mint Leaves |
| セリウス | Cerius | 13.8 | speaks |
| 精霊王 | Grand Abbot (Quest 64: Grand Abbott) | 13.17 | other words after boss 0 |
| アッシ | Gelis | 13.15 | speaks |
| ヴェネル | Fergus | 13.6 | speaks |
| マルモア | Cristole | 14.0 | speaks |
| スコットフォルト | Scottfort | 14.1 | other words after boss 0 |
| グラント | Grant | 14.0 | speaks |
| ギプスン | Gibson | 14.3 | other words after boss 0 |
| カークス | Hew | 14.0 | speaks |
| パサルト | Pasart | 14.2 | other words after boss 0 |
| フェルゼン | Felzen | 14.1 | other words after boss 0 |
| ケイト | Kate | 14.11 | speaks |
| フローラ | Flora | 14.14 | other words after boss 0 |
| ティム | Tim | 15.9 | speaks |
| キティ | Katie | 15.4 | speaks |
| エクセル | Elspet | 15.1 | speaks |
| フォンダ | Agnes | 15.5 | inn |
| ギャラント | Ingram | 15.11 | gives White Wings |
| ホリー | Holly | 15.2 | speaks |
| エポナ | Epona | 15.13, 26.3 | inn; other words after boss 2 |
| マルガ | Marion | 16.21 | other words after boss 0 |
| クルクス | Curtis | 16.5 | other words after boss 0 |
| マテリア | Davy | 16.13 | other words after boss 0 |
| ロックス | Rocks | 16.13 | other words after boss 0 |
| クレイ | Clay | 16.6 | other words after boss 0 |
| ペトラ | Annabell | 16.3 | other words after boss 0 |
| マーブル | Mable | 16.13 | gives Dew Drop |
| クラレ | Claire | 16.1 | other words after boss 0 |
| コール | Walter | 16.4 | other words after boss 0 |
| キスリング | Thom | 16.14 | gives Yellow Wings |
| グラーバ | Gilbert | 16.7 | inn |
| スチーブ | Steve | 16.10 | other words after boss 0 |
| マギー | Maggie | 16.13 | gives Honey Bread |
| テルマ | Teruma | 16.15 | inn |
| アーカート | Arkart | 16.19 | speaks |
| ナルチーゾ | Naltese | 17.3 | speaks |
| レイラ | Leila | 17.6, 17.7 | other words after boss 1; other words after boss 2 |
| バナバン | Donovan | 17.0 | other words after boss 2 |
| パブル | Alexandir | 17.0 | inn |
| ガリータ | Galita | 17.0 | gives Mint Leaves |
| オルテン | Olden | 18.2 | speaks |
| ローザ | Rosa | 18.2 | speaks |
| カメリア | Camelia | 18.0 | speaks |
| プリム | Margeret | 18.0 | speaks |
| グリヨン | Glion | 18.3 | speaks |
| ジーリョ | Jiryo | 18.4 | gives Blue Wings |
| ドロージェ | Dorothy | 18.7 | inn |
| ロイド | Lloyd | 18.5 | other words after boss 1 |
| ジェフ | Jeff | 18.5 | other words after boss 1 |
| エフネ | Efna | 18.6 | inn |
| マイス | Micah | 20.0 | other words after boss 1 |
| ゲルス | Gelus | 20.1 | other words after boss 1 |
| バイツェン | Byson | 20.0 | other words after boss 1 |
| ヘクト | Hector | 20.2 | gives Honey Bread |
| リオン | Leonardo | 20.7, 30.15 | other words after boss 1; inn |
| ティティ | Tilly | 20.8 | other words after boss 1 |
| アネット | Anette | 20.11 | gives Green Wings |
| ライシャ | Rysha | 20.5 | inn |
| ディアナ | Deanna | 21.5 | other words after boss 4 |
| ビリアム | William | 21.11 | other words after boss 4 |
| ジンク | Zing | 21.6 | speaks |
| レンビル | Lenbil | 21.5 | other words after boss 3 |
| リントン | Linton | 21.5 | other words after boss 4 |
| ザファ | Zafa | 21.1 | speaks |
| パルー | Balu | 21.1 | speaks |
| ラルド | Jared | 21.4 | other words after boss 4 |
| ダモン | Damon | 21.3 | other words after boss 3 |
| イアン | Ian | 21.0 | speaks |
| ドルゴ | Dolgo | 22.3 | speaks |
| オパル | Opal | 22.11 | speaks |
| コラル | Coral | 22.11 | speaks |
| アンバー | Amber | 22.6 | speaks |
| イボリー | Elle | 22.9 | speaks |
| ディオ | Dio | 22.20 | speaks |
| ローチ | Roach | 22.20 | speaks |
| シンディ | Cindy | 22.20 | speaks |
| レット | Rhett | 22.20 | gives Heroes Drink |
| クラウン | Canny | 22.14 | inn |
| タルコ | Talco | 22.4 | speaks |
| リング | Ring | 22.21 | gives Red Wings |
| ティナ | Tina | 22.2 | speaks |
| バスチオン | Sabastian | 22.22 | inn |
| トーム | Tom | 23.14 | gives Black Wings |
| コルレス | Kolles | 23.11 | speaks |
| ブフ | Stewart | 23.8 | inn |
| テンペラ | Tinvel | 23.15 | speaks |
| ヒッツエ | Hersh | 23.15 | speaks |
| ヴェルク | Vilgue | 23.16 | speaks |
| バレンヌ | Valens | 23.17 | speaks |
| アンチュ | Andrew | 23.17 | speaks |
| ソロデイ | Roddy | 23.18 | speaks |
| ファッケル | Morris | 23.18 | gives Heroes Drink |
| ゾンネ | Zonne | 23.2 | other words after boss 4 |
| リューレ | Ryure | 23.6 | speaks |
| ベンチー | Janat | 23.6 | speaks |
| ブロンズ | Bronze | 23.5 | gives Healing Potion |
| ギャリソン | Gelson | 23.19 | inn |
| ウォルト | Walt | 23.20 | speaks |
| ダーザ | Edward | 23.0 | inn |
| パシオン | Bation | 23.22 | inn |
| ラルヴァ | Lavaar | 24.0 | speaks |
| ビヨルン | Boren | 25.3 | inn |
| マッカラン | Macren | 25.4 | other words after boss 2 |
| コロン | Colleen | 25.0 | other words after boss 2 |
| チャッピー | Chappy | 26.3 | inn |
| バート | Bart (translation: Bartholomy) | 30.13 | speaks |
| ベルダ | Kelly | 32.1 | other words after boss 2 |
<!-- end -->
