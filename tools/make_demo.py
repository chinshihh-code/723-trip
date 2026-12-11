"""由 index.html 產生 demo.html（展示版：不含真實姓名、匯款帳號，不連任何後台）。
用法：python3 tools/make_demo.py   （index.html 有改時重跑一次即可）"""
import re, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
s = (root / "index.html").read_text(encoding="utf-8")

def must(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, f"預期 {count} 處，找到 {n} 處：{old[:40]}"
    s = s.replace(old, new)

# 1) 不讓搜尋引擎收錄＋展示版橫幅
must("<head>", '<head>\n<meta name="robots" content="noindex,nofollow">')
s = re.sub(r"(<body[^>]*>)", r'''\1
<div style="position:sticky;top:0;z-index:999;background:#c0392b;color:#fff;text-align:center;font-weight:700;padding:8px 10px;font-size:.92rem">
  👀 展示版｜名單為範例資料，按鈕可以試按，但不會真的送出</div>''', s, count=1)

# 2) 人名、匯款資訊
s = s.replace("（例：曼熹媽媽）", "（例：小明媽媽）")
s = s.replace("軒銘爸爸／軒銘媽媽", "班遊窗口").replace("軒銘爸爸／媽媽", "班遊窗口").replace("軒銘爸爸", "班遊窗口")
s = re.sub(r"💳 匯款資訊：[^<]*", "💳 匯款資訊：（展示版不顯示）", s)
s = re.sub(r"const STUDENTS = \[.*?\];", lambda m: "const STUDENTS = " + json.dumps(
    [[n, "○○"] for n in range(1, 36)], ensure_ascii=False) + ";", s, count=1, flags=re.S)
s = re.sub(r'const GUESTS = \{[^}]*\};', 'const GUESTS = {722:"722 ○○家"};', s, count=1)
for bad in ["軒銘", "遲文芳", "065506000917", "曼熹", "沁婷", "江浩宇"]:
    assert bad not in s, bad

# 3) 後台改成假的（不連真正的試算表）
s = re.sub(r'const API_URL = "[^"]*";', 'const API_URL = "https://script.google.com/demo-signup";', s, count=1)
s = re.sub(r'const ITIN_API = "[^"]*";', 'const ITIN_API = "https://script.google.com/demo-itin";', s, count=1)
assert "AKfycb" not in s

s = s.replace("延長至今晚 11/26（四）23:59 截止｜", "").replace("延長至 11/26（四）23:59 截止", "報名開放中")
# 4) 截止時間改成「3 天後」，展示時表單是開放的
s = re.sub(r'const DEADLINE = new Date\("[^"]*"\);', 'const DEADLINE = new Date(Date.now() + 3*864e5);', s, count=1)

BOOKINGS = [  # 座號, 房型, 大人, 小孩, 午餐, 狀態, 已匯款
 (5,"camper",2,1,3,"已預定","y"),(13,"yard",4,0,4,"已預定","y"),(3,"quad",4,0,4,"已預定","y"),
 (24,"quad",4,0,4,"已預定","y"),(34,"deluxe",5,0,5,"已預定","y"),(21,"camper",3,1,4,"已報名","y"),
 (7,"quad",3,0,3,"已報名","y"),(2,"double",2,0,2,"已報名","y"),(4,"quad",3,1,4,"已報名","y"),
 (33,"quad",4,2,6,"已報名","y"),(30,"camper",3,0,0,"已報名","y"),(8,"quad",3,1,4,"已報名","y"),
 (1,"quad",4,0,4,"已報名","y"),(23,"camper",4,0,0,"已報名","y"),(722,"camper",3,0,3,"已報名","y")]
bk = [dict(seat=a, room=b, adults=c, kids=d, lunch=e, status=f, paid=g) for a,b,c,d,e,f,g in BOOKINGS]
DAYS = [
 {"date":"1/30（六）Day 1","items":[
  {"time":"10:00","title":"苗栗大湖採草莓","place":"苗栗大湖草莓園","content":"各家自行開車前往"},
  {"time":"12:00","title":"苗栗大湖午餐","place":"餐廳待定","content":""},
  {"time":"14:00","title":"自然風情景觀渡假民宿","place":"369苗栗縣卓蘭鎮西坪里134-7號","content":""},
  {"time":"14:30","title":"🍕 披薩 DIY","place":"自然風情景觀渡假民宿","content":"統計人數:"},
  {"time":"16:00-18:00","title":"大草皮活動","place":"自然風情景觀渡假民宿","content":""},
  {"time":"18:30-20:30","title":"🐷 烤乳豬晚餐","place":"自然風情景觀渡假民宿","content":""},
  {"time":"22:00~","title":"✨ 星空夜聊","place":"自然風情景觀渡假民宿","content":"22:00 後請降低音量"}]},
 {"date":"1/31（日）Day 2","items":[
  {"time":"8:00~9:00","title":"民宿早餐、晨間散步","place":"自然風情景觀渡假民宿","content":""},
  {"time":"11:00","title":"退房","place":"自然風情景觀渡假民宿","content":""},
  {"time":"11:30","title":"🐟 鯉魚潭活魚午餐","place":"","content":"餐廳與費用後續公告"},
  {"time":"13:00","title":"自由順遊(勝興車站、龍騰斷橋、天空之城)","place":"","content":"各家自由安排"},
  {"time":"下午","title":"返家","place":"","content":""}]}]

FAKE = """<script>
/* 展示版：攔截所有後台請求，回傳範例資料；什麼都不會真的存起來 */
(function(){
  const BK = %s;
  const PLAN = { days: %s, version: "1", updated: "（展示版）", rooms: {"5":"A1","13":"庭園","3":"B2"} };
  const realFetch = window.fetch.bind(window);
  const reply = o => Promise.resolve(new Response(JSON.stringify(o), { headers: { "Content-Type": "application/json" } }));
  window.fetch = function(url, opt){
    const u = String(url);
    if (!u.startsWith("https://script.google.com/demo-")) return realFetch(url, opt);
    const itin = u.includes("demo-itin");
    let b = null; try { b = opt && opt.body ? JSON.parse(opt.body) : null; } catch(e){}
    if (!b) return reply(itin ? PLAN : { bookings: BK });
    if (b.action === "check") return reply({ ok: true });
    if (b.action === "save") { PLAN.days = b.days; PLAN.version = String(+PLAN.version + 1); return reply(Object.assign({ ok: true }, PLAN)); }
    if (b.action === "saveRooms") { Object.keys(b.rooms||{}).forEach(k => { if (b.rooms[k]) PLAN.rooms[k] = b.rooms[k]; else delete PLAN.rooms[k]; }); return reply({ ok: true, rooms: PLAN.rooms }); }
    if (b.action === "pay") { const x = BK.find(z => String(z.seat) === String(b.seat)); if (x) x.paid = "y"; return reply({ ok: true }); }
    if (b.action === "lunch") { const x = BK.find(z => String(z.seat) === String(b.seat)); if (x) x.lunch = b.lunch; return reply({ ok: true }); }
    BK.push({ seat: b.seat, room: b.room, adults: b.adults, kids: b.kids, lunch: b.lunch, status: "已報名", paid: "" });
    return reply({ ok: true, status: "已報名" });
  };
})();
</script>
""" % (json.dumps(bk, ensure_ascii=False), json.dumps(DAYS, ensure_ascii=False))
i = s.index("<script>")
s = s[:i] + FAKE + s[i:]
(root / "demo.html").write_text(s, encoding="utf-8")
print("demo.html OK")
