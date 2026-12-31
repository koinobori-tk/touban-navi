"""当番情報を医師会サイトから取り込み、site/data.json を更新する（標準ライブラリのみ）。
読めなかった分は前回のデータを残し、終了コード1で知らせる（GitHubから失敗メールが届く）。"""
import calendar, datetime as dt, json, re, sys, time, unicodedata, urllib.parse, urllib.request
from html.parser import HTMLParser
from pathlib import Path

DATA = Path(__file__).parent / "site" / "data.json"
OTARU = ["https://www.otmed.or.jp/touban001/", "https://www.otmed.or.jp/touban001/touban002/"]
SAPPORO = "https://www.spmed.jp/shinryo/index.php?next={}"
DAYS = 14
TEL = re.compile(r"^0\d{1,4}-\d{1,4}-\d{4}$")

def norm(s):
    s = re.sub(r"\s+", " ", s.replace("\u3000", " ")).strip()
    # 数字・ハイフンだけ半角にそろえ、病院名の漢字は変えない
    s = "".join(unicodedata.normalize("NFKC", c) if "\uff10" <= c <= "\uff19" or c in "：" else c for c in s)
    return re.sub(r"(?<=\d)[－−‐―ー](?=\d)", "-", s)

class Rows(HTMLParser):
    """見出し・本文と表の行を、出てきた順に取り出す"""
    def __init__(self):
        super().__init__(); self.out = []; self.row = None; self.cell = None; self.skip = 0
    def handle_starttag(self, t, a):
        if t in ("script", "style"): self.skip += 1
        elif t == "tr": self.row = []
        elif t in ("td", "th") and self.row is not None: self.cell = ""
        elif t == "br" and self.cell is not None: self.cell += " "
    def handle_endtag(self, t):
        if t in ("script", "style"): self.skip -= 1
        elif t in ("td", "th") and self.cell is not None: self.row.append(norm(self.cell)); self.cell = None
        elif t == "tr" and self.row is not None: self.out.append(self.row); self.row = None
    def handle_data(self, d):
        if self.skip: return
        if self.cell is not None: self.cell += d
        elif self.row is None and d.strip(): self.out.append(norm(d))

def parse(html):
    p = Rows(); p.feed(html); return p.out

def parse_otaru(html, today):
    items, date, dept = [], None, None
    for r in parse(html):
        if not isinstance(r, list) or len(r) < 3 or not TEL.match(r[-1]): continue
        for c in r[:-3]:
            m = re.search(r"(\d+)月(\d+)日", c)
            if m:
                mo, da = int(m[1]), int(m[2])
                y = min((today.year + i for i in (-1, 0, 1)), key=lambda y: abs((dt.date(y, mo, 1) - today).days))
                date, dept = dt.date(y, mo, da), None
                w = re.search(r"[（(]([月火水木金土日])", c)
                if w and "月火水木金土日"[date.weekday()] != w[1]: raise ValueError(f"曜日が合わない: {c}")
            elif c in ("内科", "外科", "小児科"): dept = c
            else: raise ValueError(f"知らない列: {c}")
        if not date or not dept: raise ValueError(f"日付か診療科がない: {r}")
        items.append(dict(d=str(date), a="小樽", k=dept, n=r[-3], t=r[-1], p=r[-2], s="09:00", e="12:00" if dept == "小児科" else "17:00"))
    if len(items) < 6 or not {"内科", "外科"} <= {i["k"] for i in items}: raise ValueError(f"件数が少なすぎる: {len(items)}件")
    if len({i["d"][:7] for i in items}) != 1: raise ValueError("複数の月が混ざっている")
    return items

def parse_sapporo(html, date):
    out = parse(html); texts = [x for x in out if isinstance(x, str)]
    head = next((m for x in texts if (m := re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日[（(]", x))), None)
    if not head or dt.date(*map(int, head.groups())) != date: raise ValueError("表示された日付が違う")
    i = next((n for n, x in enumerate(out) if x == "外科系初期救急病院"), None)
    if i is None: raise ValueError("外科の表がない")
    items = []
    for r in out[i:]:
        if not isinstance(r, list) or len(r) != 4 or not TEL.match(r[3]): continue
        m = re.search(r"(\d+)時(\d+)分\s*[～〜~-]\s*(翌朝|翌日|翌)?\s*(\d+)時(\d+)分", r[0])
        if not m: raise ValueError(f"時間が読めない: {r[0]}")
        items.append(dict(d=str(date), a="札幌", k="外科", n=r[1], t=r[3], p="札幌市" + r[2].removeprefix("札幌市"),
                          s=f"{int(m[1]):02}:{m[2]}", e=("+" if m[3] else "") + f"{int(m[4]):02}:{m[5]}"))
    if not items: raise ValueError("外科の病院が0件")
    # オーンズに近い手稲区・西区を先に
    return sorted(items, key=lambda x: 0 if "手稲区" in x["p"] else 1 if "札幌市西区" in x["p"] else 2)

def get(url):
    for n in range(3):
        try:
            q = urllib.request.Request(url, headers={"User-Agent": "touban-navi/1.0 (ski patrol duty-hospital viewer; 2 runs/day)"})
            with urllib.request.urlopen(q, timeout=30) as r: return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
        except Exception:
            if n == 2: raise
            time.sleep(5 * (n + 1))

GSI = "https://msearch.gsi.go.jp/address-search/AddressSearch?q="
# 当番表に出てこない固定の病院（index.html の住所と同じ書き方にする）
FIXED = ["小樽市銭函3丁目298", "小樽市若松1丁目1-1", "小樽市築港10-1", "小樽市稲穂1丁目4-1", "小樽市住ノ江1丁目6-15", "小樽市住ノ江1丁目7-16",
         "小樽市新光1丁目21-5", "小樽市入船2丁目2-18", "小樽市見晴町8-24", "小樽市入船2丁目3-5", "小樽市新光2丁目21-25",
         "札幌市中央区大通西19丁目", "札幌市中央区南7条西10丁目"]

def kan(s):
    """「五条」「十二丁目」などの漢数字を数字に直す"""
    def num(m):
        a, t, b = m[1].partition("十"); d = "〇一二三四五六七八九"
        v = (d.index(a) if a else 1) * 10 + (d.index(b) if b else 0) if t else int("".join(str(d.index(c)) for c in a))
        return str(v)
    return re.sub(r"([一二三四五六七八九十]+)(?=条|丁目)", num, unicodedata.normalize("NFKC", s))

def locate(addr, fetch):
    """町名と丁目まで一致した結果だけを使う"""
    m = re.match(r"(.+?丁目)", addr) or re.match(r"(\D+)", addr)
    for r in json.loads(fetch(GSI + urllib.parse.quote(addr))):
        if kan(r["properties"]["title"]).startswith("北海道" + m[1]):
            x, y = r["geometry"]["coordinates"]; return [round(y, 5), round(x, 5)]
    return None

def add_geo(data, fetch=get, wait=0.5):
    geo = data.setdefault("geo", {}); want = {*FIXED, *(x["p"] for x in data["duty"])}
    for a in sorted(want - geo.keys()):
        try:
            g = locate(a, fetch)
            if g: geo[a] = g
            else: print("位置が見つからない:", a)
        except Exception as e: print("位置の検索に失敗:", a, e)
        time.sleep(wait)
    data["geo"] = {a: geo[a] for a in sorted(want & geo.keys())}

def update(data, today, fetch=get, wait=1.0):
    errs, src = [], data.setdefault("sources", {"otaru": data["checked"], "sapporo": data["checked"]})
    for i, url in enumerate(OTARU):
        try:
            new = parse_otaru(fetch(url), today); mon = new[0]["d"][:7]
            data["duty"] = [x for x in data["duty"] if not (x["a"] == "小樽" and x["d"][:7] == mon)] + new
            y, m = map(int, mon.split("-")); c = data["covered"]["otaru"]
            first, last = f"{mon}-01", f"{mon}-{calendar.monthrange(y, m)[1]}"
            if first <= str(dt.date.fromisoformat(c["to"]) + dt.timedelta(1)): c["to"] = max(c["to"], last)
            else: c.update({"from": first, "to": last})
            if i == 0: src["otaru"] = str(today)
        except Exception as e:
            # 翌月分は月の途中まで未掲載のことがあるので、失敗扱いにしない
            print(f"小樽{'今月' if i == 0 else '翌月'}: {e}")
            if i == 0: errs.append("小樽")
    bad = []
    for n in range(DAYS):
        day = today + dt.timedelta(n); s = str(day)
        if s in data.get("locked", []): continue
        try:
            new = parse_sapporo(fetch(SAPPORO.format(s)), day)
            data["duty"] = [x for x in data["duty"] if not (x["a"] == "札幌" and x["d"] == s)] + new
            data["covered"]["sapporo"] = sorted({*data["covered"]["sapporo"], s})
        except Exception as e:
            print(f"札幌 {s}: {e}"); bad.append(s)
            if len(bad) >= 3 and len(bad) == n + 1: break
        time.sleep(wait)
    if bad: errs.append("札幌")
    else: src["sapporo"] = str(today)
    data["checked"] = min(src.values())
    old = str(today - dt.timedelta(3))
    data["duty"] = sorted((x for x in data["duty"] if x["d"] >= old), key=lambda x: (x["d"], x["a"] != "小樽"))
    data["covered"]["sapporo"] = [x for x in data["covered"]["sapporo"] if x >= old]
    return errs

if __name__ == "__main__":
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()
    data = json.loads(DATA.read_text("utf-8"))
    errs = update(data, today)
    add_geo(data)  # 距離が出ないだけなので、失敗しても更新は続ける
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print("更新できなかった:" if errs else "更新完了", *errs); sys.exit(bool(errs))
