"""Hukukcu dogrulama seti: 50 (sorgu, madde) cifti, kor (blind) siralanmis.
Cikti: validation/hukukcu_sorular.html (avukata gidecek; PDF'e cevrilir), validation/cevap_sablonu.txt,
validation/_anahtar.json (GIZLI: cift turleri, bunu avukata gonderme; .gitignore'da)."""
import json, re, random, pathlib, html, collections
ROOT = pathlib.Path(__file__).parent; OUT = ROOT / "validation"; OUT.mkdir(exist_ok=True)
rl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
docs = rl(ROOT / "data" / "corpus.jsonl"); qs = {q["id"]: q for q in rl(ROOT / "queries" / "queries.jsonl")}
madde = collections.OrderedDict()
for d in docs: madde.setdefault(d["madde_id"], []).append(d)
info = {m: (v[0]["kanun"], v[0]["madde"], v[0]["baslik"], v[0]["kaynak"], "\n".join(c["metin"] for c in v)) for m, v in madde.items()}
rng = random.Random(20261212)
# --- LLM denetimi (sistem birincisi, altin disi) ---
audit = {}
for f in sorted((ROOT / "queries" / "audit").glob("audit_b*.md")):
    for blk in re.split(r"\n## (a\d+)\n", f.read_text(encoding="utf-8"))[1:]:
        pass
    parts = re.split(r"\n## (a\d+)\n", "\n" + f.read_text(encoding="utf-8"))
    for k, body in zip(parts[1::2], parts[2::2]):
        mq = re.search(r"Sorgu: (.*?)\n\nMadde (\S+?):", body, re.S)
        if mq: audit[k] = (mq.group(1).strip(), mq.group(2))
dec = {}
for f in (ROOT / "queries" / "audit").glob("sonuc_b*.txt"):
    for l in f.read_text(encoding="utf-8").splitlines():
        l = l.strip()
        if l.startswith("{"):
            try: j = json.loads(l); dec[j["k"]] = j["karar"]
            except Exception: pass
q_by_text = {q["query"].strip(): q for q in qs.values()}
S_pool = collections.defaultdict(list)
for k, (qt, mid) in audit.items():
    q = q_by_text.get(qt)
    if q and mid in info and mid not in q["gold"] and mid not in q["disputed"] and k in dec: S_pool[dec[k]].append((q["id"], mid, dec[k]))
used_q = set(); items = []
def take(kind, q, m, extra=None):
    items.append(dict(tur=kind, q=q, m=m, **(extra or {}))); used_q.add(q)
# S: 2 EVET + 4 KISMEN + 4 HAYIR (denetim kararina gore), benzersiz sorgu
for lab, cnt in (("EVET", 2), ("KISMEN", 4), ("HAYIR", 4)):
    pool = S_pool[lab][:]; rng.shuffle(pool); got = 0
    for q, m, d in pool:
        if q in used_q: continue
        take("S_sistem_birincisi", q, m, {"llm_denetim": d}); got += 1
        if got == cnt: break
# G: 20 altin cift: her kaynaktan >=1, >=2 tane Mesafeli m15, claude/neon dengeli
gold_pairs = [(q["id"], g) for q in qs.values() for g in q["gold"] if q["id"] not in used_q]
def pick_gold():
    for _ in range(2000):
        rng.shuffle(gold_pairs); chosen = []; uq = set()
        def add(pred, n):
            c = 0
            for q, g in gold_pairs:
                if c == n: break
                if q in uq or q in used_q or not pred(q, g): continue
                chosen.append((q, g)); uq.add(q); c += 1
            return c == n
        if not add(lambda q, g: g == "mesafeli-sozlesmeler-yonetmeligi-m15", 2): continue
        ok = True
        for src in {v[3] for v in info.values()}:
            if any(info[g][3] == src for q, g in chosen): continue
            ok &= add(lambda q, g, s=src: info[g][3] == s, 1)
        if not ok or len(chosen) > 20: continue
        add(lambda q, g: True, 20 - len(chosen))
        if len(chosen) != 20: continue
        gc = sum(1 for q, g in chosen if qs[q]["generator"] == "claude")
        if 8 <= gc <= 12: return chosen
    raise SystemExit("G secilemedi")
for q, g in pick_gold(): take("G_altin", q, g)
# D: 10 tartismali (yalniz bir etiketleyicinin sectigi)
dp = [(q["id"], d) for q in qs.values() for d in q["disputed"] if d not in q["gold"] and q["id"] not in used_q]
rng.shuffle(dp); dgen = collections.Counter()
for q, d in dp:
    if sum(1 for x in items if x["tur"] == "D_tartismali") == 10: break
    if q in used_q or dgen[qs[q]["generator"]] >= 5: continue
    take("D_tartismali", q, d); dgen[qs[q]["generator"]] += 1
# N: 5 zor negatif (ayni kaynak, ilgisiz madde) + 5 kolay negatif (baska kaynak)
allm = list(info); neg_q = [q for q in qs if q not in used_q]; rng.shuffle(neg_q)
def bad(q, m): return m in qs[q]["gold"] or m in qs[q]["disputed"]
hard = easy = 0
for q in neg_q:
    if hard == 5 and easy == 5: break
    src = info[qs[q]["gold"][0]][3]
    if hard < 5:
        c = [m for m in allm if info[m][3] == src and not bad(q, m)]; take("N_zor_negatif", q, rng.choice(c)); hard += 1
    elif easy < 5:
        c = [m for m in allm if info[m][3] != src and not bad(q, m)]; take("N_kolay_negatif", q, rng.choice(c)); easy += 1
assert len(items) == 50, len(items)
rng.shuffle(items)
for i, it in enumerate(items, 1): it["no"] = i
(OUT / "_anahtar.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
# --- avukata gidecek belge ---
E = html.escape
css = "body{font-family:Segoe UI,Arial,sans-serif;font-size:12.5px;line-height:1.45;max-width:780px;margin:auto}h1{font-size:20px}.k{border:1px solid #888;border-radius:6px;padding:10px;margin:14px 0;page-break-inside:avoid}.m{background:#f4f4f4;padding:6px 8px;margin:6px 0;white-space:pre-wrap;font-size:12px}.o{margin-top:6px}.s{font-weight:600}"
H = ["<meta charset=utf-8><style>"+css+"</style>", "<h1>Tüketici hukuku madde eşleştirme kontrolü (50 soru)</h1>",
"<p><b>Amaç.</b> Bir araştırma projesinde, yapay zekâ ile <u>yazılmış</u> kurgusal tüketici şikayetleri ilgili kanun/yönetmelik maddeleriyle eşleştiriliyor. Aşağıdaki 50 soruda bir şikayet ve bir madde var. Sizden <b>bu maddenin o şikayetin cevabı olarak gösterilmesinin uygun olup olmadığını</b> işaretlemeniz isteniyor. Hukuki tavsiye değildir; şikayetlerin hiçbiri gerçek kişiye ait değildir.</p>",
"<p><b>Seçenekler.</b> <b>Doğru</b>: madde, şikayet sahibinin sorununu doğrudan düzenliyor / sorunun cevabı bu maddede. <b>Kısmen</b>: madde ilgili ama tek başına yeterli değil ya da daha uygun başka bir madde var. <b>Yanlış</b>: madde şikayetle ilgisiz ya da yanlış. Emin değilseniz <b>Kısmen</b> deyin; isterseniz not yazın.</p>",
"<p><b>Notlar.</b> Maddeler mevzuat.gov.tr'deki 2026-12-11 tarihli birleştirilmiş metinlerdir (6502, 6563, 6098 TBK'nın ilgili maddeleri ve ilgili yönetmelikler). Soruların bir kısmı kasıtlı olarak ilgisiz madde içerir; bu normaldir. Tahmini süre 30-45 dakika.</p>",
"<p><b>Nasıl cevap verirsiniz.</b> <i>cevap_sablonu.txt</i> dosyasında her numaranın yanına D, K veya Y yazıp geri gönderebilir ya da mesajla \"1-D, 2-Y, 3-K ...\" şeklinde yazabilirsiniz. Gerekirse not: \"7-K (daha uygun madde: 6502 m.11)\".</p>",
"<p><b>İsim ve kullanım.</b> Cevaplarınız yalnız toplu oranlar olarak (örn. \"etiketlerin %X'i hukukçu ile uyuştu\") raporlanır. Adınızın teşekkür kısmında anılmasını isteyip istemediğinizi ayrıca belirtin; belirtmezseniz anılmayacaksınız.</p><hr>"]
for it in items:
    k, mi, mt = qs[it["q"]]["query"], it["m"], info[it["m"]]
    H.append(f'<div class="k"><div class="s">Soru {it["no"]}</div><p><b>Şikayet:</b> “{E(k)}”</p><p><b>Madde:</b> {E(mt[0])} — {E(mt[1])} ({E(mt[2])})</p><div class="m">{E(mt[4])}</div><div class="o">☐ Doğru &nbsp;&nbsp; ☐ Kısmen &nbsp;&nbsp; ☐ Yanlış &nbsp;&nbsp;&nbsp; Not / daha uygun madde: ______________________</div></div>')
(OUT / "hukukcu_sorular.html").write_text("\n".join(H), encoding="utf-8")
(OUT / "cevap_sablonu.txt").write_text("Her numaranin yanina D (Dogru), K (Kismen) veya Y (Yanlis) yazin; istege bagli not ekleyin.\n\n" + "\n".join(f"{i}: " for i in range(1, 51)) + "\n", encoding="utf-8")
print("tur dagilimi:", dict(collections.Counter(i["tur"] for i in items)), "| sorgu:", len({i["q"] for i in items}), "| uretici:", dict(collections.Counter(qs[i["q"]]["generator"] for i in items)))
