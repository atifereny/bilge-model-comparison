"""validation/hukukcu_sorular.html -> telefonda calisan tek dosyalik form (../hukukcu_form.html).
Buyuk dugmeler, otomatik kayit (tarayici), ilerleme sayaci, sonunda "1: D, 2: K ..." metni uretir; kopyala / WhatsApp ile gonder.
Cevap metni validation/cevaplar.txt'ye yapistirilip analyze_lawyer.py ile islenir."""
import re, pathlib
ROOT = pathlib.Path(__file__).parent
src = (ROOT / "validation" / "hukukcu_sorular.html").read_text(encoding="utf-8")
head, *blocks = src.split('<div class="k">')
out = []
for b in blocks:
    no = int(re.search(r'<div class="s">Soru (\d+)</div>', b).group(1))
    opts = "".join(f'<label class="b"><input type="radio" name="q{no}" value="{v}"><span>{t}</span></label>' for v, t in (("D", "Doğru"), ("K", "Kısmen"), ("Y", "Yanlış")))
    form = f'<div class="o2" id="o{no}">{opts}<input class="n" name="n{no}" placeholder="Not / daha uygun madde (isteğe bağlı)"></div>'
    b2, k = re.subn(r'<div class="o">.*?</div>', form, b, count=1, flags=re.S)
    assert k == 1, no
    out.append(f'<div class="k" id="s{no}">' + b2)
assert len(out) == 50
css = """<meta name=viewport content="width=device-width,initial-scale=1"><style>*{box-sizing:border-box}
body{font:17px/1.5 system-ui,sans-serif;margin:0 auto;max-width:720px;padding:12px;color:#111}
.k{border:1px solid #ccc;border-radius:10px;padding:12px;margin:14px 0}.k.ok{border-color:#2e7d32;background:#f3faf3}
.s{font-weight:700;color:#555}.m{background:#f3f3f3;padding:8px;border-radius:6px;font-size:15px;max-height:12em;overflow:auto}
.o2{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}.b{flex:1;min-width:90px}.b input{display:none}
.b span{display:block;text-align:center;padding:14px 6px;border:2px solid #888;border-radius:10px;font-weight:600}
.b input:checked+span{background:#1565c0;border-color:#1565c0;color:#fff}.n{flex:1 1 100%;padding:10px;font-size:16px;border:1px solid #bbb;border-radius:8px}
#bar{position:sticky;top:0;background:#fff;padding:6px 0;border-bottom:1px solid #ddd;font-weight:700;z-index:5}
button{font-size:17px;padding:14px;border-radius:10px;border:0;background:#1565c0;color:#fff;width:100%;margin:6px 0}
textarea{width:100%;height:12em;font-size:15px}</style>"""
js = """<div id=bar>Cevaplanan: <span id=c>0</span>/50</div>
<p id=fin><button onclick="mk()">Cevapları oluştur</button><textarea id=t readonly placeholder="Cevaplar burada görünecek"></textarea>
<button onclick="navigator.clipboard.writeText(t.value).then(()=>alert('Kopyalandı'))">Kopyala</button>
<button onclick="location.href='https://wa.me/?text='+encodeURIComponent(t.value)">WhatsApp ile gönder</button></p>
<script>
const S=JSON.parse(localStorage.getItem('hk')||'{}');
document.querySelectorAll('input').forEach(i=>{if(i.type=='radio'){i.checked=S[i.name]==i.value}else if(S[i.name])i.value=S[i.name];
i.addEventListener('input',()=>{S[i.name]=i.value;localStorage.setItem('hk',JSON.stringify(S));cnt()})});
function cnt(){let n=0;for(let q=1;q<=50;q++){const r=S['q'+q];if(r)n++;document.getElementById('s'+q).classList.toggle('ok',!!r)}c.textContent=n}
function mk(){let o=[],e=[];for(let q=1;q<=50;q++){const r=S['q'+q];if(!r){e.push(q);continue}o.push(q+': '+r+(S['n'+q]?' '+S['n'+q]:''))}
t.value=o.join('\\n')+(e.length?'\\n\\n(boş: '+e.join(', ')+')':'')}
cnt();
</script>"""
(ROOT.parent / "hukukcu_form.html").write_text(head.replace("<style>", "<style>", 1).split("</style>")[0] + "</style>" + css + "".join(out) + js, encoding="utf-8")
print("ok")
