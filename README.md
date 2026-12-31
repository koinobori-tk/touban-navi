# 当番病院ナビ（オーンズ・アサリ）

小樽・札幌の当番病院のうち、いま受付中のところを表示するWebアプリです。医師会やスキー場の公式アプリではありません。

- `site/` … アプリ本体。GitHub Pagesで公開します。
- `site/qrcode.js` … QRコード生成（qrcode-generator 1.4.4、Kazuhiko Arase、MITライセンス）。
- `update.py` … 小樽市医師会と札幌市医師会のページから当番を読み、`site/data.json` を更新します。
- `.github/workflows/update.yml` … 毎日2回（日本時間 5:17 と 12:17 ごろ）更新して公開します。

## 準備

Settings → Pages → Source を「GitHub Actions」にします。すぐ更新したいときは Actions →「当番情報の更新と公開」→ Run workflow を押します。

## うまく動かないとき

- 読めなかった分は前回のデータを残し、GitHubから失敗の通知が届きます。
- 2日以上更新できないと、アプリの上部に警告が出ます。
- 祝日は `site/data.json` の `holidays` に2028年3月まで入っています。それ以降は追加してください。

## 確認

`python3 tests/test_update.py`

## スキー場のモード

`/#onze` と `/#asari` で最初から選んだ状態で開けます。病院の位置は `update.py` が国土地理院の住所検索で調べ、`data.json` の `geo` に保存します。平日の外来は `site/index.html` の `REG` に手入力してあり、自動更新の対象外です。
