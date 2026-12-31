import copy, datetime as dt, json, sys, unittest
from pathlib import Path
R = Path(__file__).parent.parent; sys.path.insert(0, str(R)); import update as u
O = """<h2>休日当番表【1月】</h2><table><tr><td>月・日</td><td>診療科目</td><td>病（医）院名</td><td>住所（小樽市）</td><td>電話番号</td></tr>
<tr><td rowspan=3><span>1月1日（金）</span><br><br>9:00-17:00</td><td rowspan=2>内科</td><td>髙村内科医院</td><td>小樽市赤岩1丁目15－14</td><td><a>0134-23-8141</a></td></tr>
<tr><td>松島内科</td><td>小樽市緑1丁目16－3</td><td>0134-33-0551</td></tr><tr><td>外科</td><td>小樽市立病院</td><td>小樽市若松1丁目1－1</td><td>0134-25-1211</td></tr>
<tr><td rowspan=3>1月2日（土）<br>9:00-17:00<br>※ 小児科のみ<br>9:00-12:00</td><td>内科</td><td>太田医院</td><td>小樽市稲穂3丁目1－17</td><td>0134-27-2131</td></tr>
<tr><td>外科</td><td>小樽掖済会病院</td><td>小樽市稲穂1丁目4－1</td><td>0134-24-0325</td></tr><tr><td>小児科</td><td>おたるこどもクリニック サテライト</td><td>小樽市花園3丁目15－16</td><td>0134-61-6422</td></tr></table>"""
def S(d): return f"""<div><span>{d:%Y年%m月%d日}(金)</span>の当番医</div><h2>夜間急病</h2><table><tr><td>歯科</td><td>x</td><td>y</td><td>z</td><td>011-511-7774</td></tr></table>
<h2>外科系初期救急病院</h2><table><tr><th>受付時間</th><th>医療機関</th><th>住所</th><th>電話番号</th></tr>
<tr><td>17時00分～翌朝9時00分まで</td><td><a>勤医協中央病院</a></td><td>東区東苗穂5条1丁目9-1</td><td>011-782-9111</td></tr>
<tr><td>17時00分～22時00分まで</td><td>テスト病院</td><td>手稲区1条</td><td>011-000-0000</td></tr></table>"""
T = dt.date(2027, 1, 1)
def ok(url):
    if "touban002" in url: return "<p>準備中</p>"
    return O if "otmed" in url else S(dt.date.fromisoformat(url[-10:]))
class T1(unittest.TestCase):
    def setUp(s): s.d = json.loads((R/"tests/base.json").read_text("utf-8"))
    def test_otaru_matches_photo(s):
        got = u.parse_otaru(O, dt.date(2026, 12, 31)); want = [x for x in s.d["duty"] if x["a"] == "小樽" and x["d"] in ("2027-01-01", "2027-01-02")]
        s.assertEqual(got, want)
    def test_ok(s):
        s.assertEqual(u.update(s.d, T, ok, 0), []); s.assertEqual(s.d["checked"], "2027-01-01")
        x = [i for i in s.d["duty"] if i["d"] == "2027-01-08" and i["a"] == "札幌"]
        s.assertEqual([(i["n"], i["s"], i["e"]) for i in x], [("テスト病院", "17:00", "22:00"), ("勤医協中央病院", "17:00", "+09:00")])
    def test_down_keeps_data(s):
        def bad(_): raise OSError("down")
        b = copy.deepcopy(s.d["duty"]); s.assertEqual(u.update(s.d, T, bad, 0), ["小樽", "札幌"])
        s.assertEqual({json.dumps(i) for i in s.d["duty"]}, {json.dumps(i) for i in b}); s.assertEqual(s.d["checked"], "2026-12-31")
    def test_wrong_date(s):
        with s.assertRaises(ValueError): u.parse_sapporo(S(T), dt.date(2027, 1, 5))
class T2(unittest.TestCase):
    def test_kan(s):
        s.assertEqual(u.kan("札幌市西区八軒五条東五丁目"), "札幌市西区八軒5条東5丁目"); s.assertEqual(u.kan("北三十三条東一丁目"), "北33条東1丁目"); s.assertEqual(u.kan("南二十条西十丁目"), "南20条西10丁目")
    def test_locate(s):
        J = lambda *t: json.dumps([{"geometry": {"coordinates": [141.0, 43.0 + i]}, "properties": {"title": x}} for i, x in enumerate(t)])
        s.assertEqual(u.locate("小樽市銭函3丁目298", lambda q: J("北海道小樽市銭函二丁目", "北海道小樽市銭函三丁目２９８番地")), [44.0, 141.0])
        s.assertIsNone(u.locate("小樽市見晴町8-24", lambda q: J("北海道室蘭市見晴町")))
unittest.main()
