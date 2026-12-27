#!/usr/bin/env python3
"""Pre-render announcement cards into index.html and generate province/category
static pages + sitemap.xml from jobs.json. Run after every data update.
Cards carry their deadline so browsers hide them at view time once it passes, even if a publish is delayed."""
import json, html, pathlib, datetime, re

ROOT = pathlib.Path(__file__).parent
BASE = "https://kregyu.github.io"
PROVINCES = [("北京","beijing"),("天津","tianjin"),("河北","hebei"),("山西","shanxi"),("内蒙古","neimenggu"),
("辽宁","liaoning"),("吉林","jilin"),("黑龙江","heilongjiang"),("上海","shanghai"),("江苏","jiangsu"),
("浙江","zhejiang"),("安徽","anhui"),("福建","fujian"),("江西","jiangxi"),("山东","shandong"),
("河南","henan"),("湖北","hubei"),("湖南","hunan"),("广东","guangdong"),("广西","guangxi"),
("海南","hainan"),("重庆","chongqing"),("四川","sichuan"),("贵州","guizhou"),("云南","yunnan"),
("西藏","xizang"),("陕西","shaanxi"),("甘肃","gansu"),("青海","qinghai"),("宁夏","ningxia"),("新疆","xinjiang")]
CATS = [("选调","xuandiao"),("事业单位","shiye"),("教师","jiaoshi"),("医疗","yiliao"),
("高校","gaoxiao"),("国企","guoqi"),("银行","yinhang")]
CAT_SEO = {"选调":"选调生报名","事业单位":"事业单位公开招聘","教师":"教师编制招聘",
"医疗":"医院事业编制招聘","高校":"高校辅导员教师招聘","国企":"国企央企校园招聘","银行":"银行校园招聘"}

def esc(s): return html.escape(str(s), quote=True)

def card(j):
    return f'''<article class="card" data-deadline="{esc(j['deadline'])}+08:00">
<div></div><div>
<h2><a href="{esc(j['url'])}" target="_blank" rel="noopener">{esc(j['title'])}</a></h2>
<div class="tags"><span class="tag">{esc(j['cat'])}</span><span class="tag nature">{esc(j['nature'])}</span><span class="tag gray">{esc(j['province'])} · {esc(j['city'])}</span><span class="tag gray">{esc(j['count'])}</span></div>
<p class="note">{esc(j['note'])}</p>
<div class="facts">报考对象：{esc(j['audience'])}　·　考试：{esc(j['exam'])}<br>来源：{esc(j['source'])}</div>
</div>
<div class="due"><div class="dl">截止 {esc(j['deadlineLabel'])}</div><a href="{esc(j['url'])}" target="_blank" rel="noopener">查看公告 →</a></div>
</article>'''

PAGE = '''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<style>
body{{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;background:#f2f5fa;color:#17202b}}
.topbar{{background:linear-gradient(90deg,#0a2a5e,#0d3a7d);color:#fff;padding:16px 20px}}
.topbar a{{color:#fff;text-decoration:none;font-weight:800;font-size:1.3rem;letter-spacing:.05em}}
.wrap{{max-width:900px;margin:0 auto;padding:24px 20px 40px}}
h1{{font-size:1.5rem}} .sub{{color:#667085;line-height:1.7}}
.card{{background:#fff;border:1px solid #e2e8f2;border-left:5px solid #175cd3;border-radius:14px;padding:18px 20px;margin-bottom:14px;display:grid;grid-template-columns:0 1fr auto;gap:16px}}
.card h2{{margin:0 0 8px;font-size:1.08rem;line-height:1.45}} .card h2 a{{color:inherit;text-decoration:none}}
.tags{{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}}
.tag{{font-size:.78rem;padding:3px 10px;border-radius:999px;background:#eaf1fe;color:#175cd3;font-weight:600}}
.tag.nature{{background:#ecfdf3;color:#027a48}} .tag.gray{{background:#f2f4f7;color:#475467}}
.note{{color:#344054;line-height:1.65;margin:0}} .facts{{color:#667085;font-size:.86rem;margin-top:9px;line-height:1.75}}
.due{{text-align:center;min-width:108px;border-left:1px solid #e2e8f2;padding-left:16px;display:flex;flex-direction:column;justify-content:center;gap:10px}}
.dl{{font-size:.8rem;color:#fff;background:#98a2b3;border-radius:999px;padding:3px 10px}}
.due a{{font-size:.86rem;color:#175cd3;text-decoration:none;font-weight:600}}
.links{{line-height:2}} .links a{{color:#175cd3;text-decoration:none;margin-right:14px}}
footer{{color:#667085;font-size:.86rem;line-height:1.85}}
@media(max-width:600px){{.card{{grid-template-columns:1fr}}.due{{border-left:none;border-top:1px solid #e2e8f2;padding:12px 0 0;flex-direction:row;align-items:center}}}}
</style><script data-goatcounter="https://shanganleida.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script></head><body>
<header class="topbar"><a href="../">上岸雷达</a></header>
<main class="wrap">
<h1>{h1}</h1>
<p class="sub">{desc}更新于 {updated}，共 <span id="count">{n}</span> 条，按报名截止从近到远。</p>
{cards}
<p class="links">{links}</p>
<footer>本站为公开公告的信息汇总与摘要，报名条件与时间以官方原文为准。由 <a href="https://github.com/kregyu">kregyu</a> 维护。</footer>
</main>
<script>
(function(){{var now=Date.now(),left=0;document.querySelectorAll("[data-deadline]").forEach(function(el){{if(new Date(el.dataset.deadline).getTime()<=now){{el.remove();}}else{{left++;}}}});var c=document.getElementById("count");if(c)c.textContent=left;}})();
</script>
</body></html>
'''

def main():
    data = json.loads((ROOT / "jobs.json").read_text(encoding="utf-8"))
    # Deadlines are Asia/Shanghai; the Actions runner clock is UTC, so
    # pin "today" to Shanghai or the nightly rebuild lags a day.
    from zoneinfo import ZoneInfo
    now = datetime.datetime.now(ZoneInfo("Asia/Shanghai"))
    today = now.date().isoformat()
    jobs = sorted([j for j in data["jobs"]
                   if datetime.datetime.fromisoformat(j["deadline"]).replace(tzinfo=ZoneInfo("Asia/Shanghai")) > now],
                  key=lambda j: j["deadline"])
    updated = data.get("updated", today)
    seo_year = now.year + 1 if now.month >= 11 else now.year

    # 1) Pre-render cards into index.html between markers
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    static = "\n".join(card(j) for j in jobs)
    block = f"<!--PRERENDER-->\n{static}\n<!--/PRERENDER-->"
    if "<!--PRERENDER-->" in index:
        index = re.sub(r"<!--PRERENDER-->.*?<!--/PRERENDER-->", block, index, flags=re.S)
    else:
        index = index.replace('<div id="list"><div class="empty">正在加载公告…</div></div>',
                              f'<div id="list">{block}</div>')
    index = index.replace("data.jobs.filter(j=>daysLeft(j.deadline)>=0)",
                          "data.jobs.filter(j=>new Date(j.deadline+'+08:00')>new Date())")
    index = index.replace('<article class="card" style=', '<article class="card" data-deadline="${j.deadline}+08:00" style=')
    expiry = ("<!--EXPIRY--><script>(function(){var now=Date.now();"
              "document.querySelectorAll('[data-deadline]').forEach(function(el){"
              "if(new Date(el.dataset.deadline).getTime()<=now)el.remove();});})();</script><!--/EXPIRY-->")
    if "<!--EXPIRY-->" in index:
        index = re.sub(r"<!--EXPIRY-->.*?<!--/EXPIRY-->", expiry, index, flags=re.S)
    else:
        index = index.replace("</body>", expiry + "</body>")
    # Keep the homepage long-tail title year current (Nov+ searches next year)
    index = re.sub(r"\d{4}年事业单位国企招聘公告汇总报名截止时间",
                   f"{seo_year}年事业单位国企招聘公告汇总报名截止时间", index)
    index = re.sub(r"\d{4}年(全国)?公务员、事业单位",
                   lambda m: f"{seo_year}年{m.group(1) or ''}公务员、事业单位", index)
    (ROOT / "index.html").write_text(index, encoding="utf-8")

    # 2) Province + category pages
    urls = ["/"]
    prov_links = " ".join(f'<a href="../p/{slug}.html">{name}</a>' for name, slug in PROVINCES)
    cat_links = " ".join(f'<a href="../c/{slug}.html">{name}招聘</a>' for name, slug in CATS)
    for name, slug in PROVINCES:
        rows = [j for j in jobs if j["province"] == name]
        page = PAGE.format(title=f"{seo_year}年{name}事业单位国企招聘报名截止时间汇总 · 上岸雷达",
                           h1=f"{name}公职国企招聘公告",
                           desc=f"{seo_year}年{name}最新公务员、事业单位、国企、教师、医疗招聘公告每日更新汇总，标清编制性质、报考对象与报名截止时间，按截止从近到远排序，附公告原文链接。",
                           url=f"{BASE}/p/{slug}.html", updated=updated, n=len(rows),
                           cards="\n".join(card(j) for j in rows) or "<p>暂无在招公告，明天更新后再来看看。</p>",
                           links=prov_links + "<br>" + cat_links)
        (ROOT / "p").mkdir(exist_ok=True)
        (ROOT / "p" / f"{slug}.html").write_text(page, encoding="utf-8")
        urls.append(f"/p/{slug}.html")
    for name, slug in CATS:
        rows = [j for j in jobs if j["cat"] == name]
        page = PAGE.format(title=f"{seo_year}年{CAT_SEO[name]}公告汇总报名截止时间 · 上岸雷达",
                           h1=f"{name}招聘公告汇总",
                           desc=f"{seo_year}年全国{CAT_SEO[name]}最新公告每日更新汇总，标清编制性质、招聘人数、报考对象与报名截止时间，按截止从近到远排序，附公告原文链接。",
                           url=f"{BASE}/c/{slug}.html", updated=updated, n=len(rows),
                           cards="\n".join(card(j) for j in rows) or "<p>暂无在招公告，明天更新后再来看看。</p>",
                           links=cat_links + "<br>" + prov_links)
        (ROOT / "c").mkdir(exist_ok=True)
        (ROOT / "c" / f"{slug}.html").write_text(page, encoding="utf-8")
        urls.append(f"/c/{slug}.html")

    # 3) Sitemap
    items = "\n".join(
        f"  <url><loc>{BASE}{u}</loc><lastmod>{updated}</lastmod><changefreq>daily</changefreq>"
        f"<priority>{'1.0' if u == '/' else '0.8'}</priority></url>" for u in urls)
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}\n</urlset>\n',
        encoding="utf-8")
    print(f"prerendered {len(jobs)} cards, {len(urls)} urls")

if __name__ == "__main__":
    main()
