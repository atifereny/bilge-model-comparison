import json, time, pathlib, numpy as np, torch
from sentence_transformers import SentenceTransformer
ROOT = pathlib.Path(__file__).parent

# Sabit model revizyonlari (Hugging Face commit); Bilge yerel klasorden yuklenir, indirme meta verisindeki commit dogrulanir.
REV = {"bge-m3": "5617a9f61b028005a4858fdac845db406aefb181", "e5-large": "3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3", "qwen3-0.6b": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", "reranker": "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e", "bilge": "fe3d333f21dca7dc28d62bffc9d9a8660f2efd16"}
def _check_bilge(root):
    meta = root / "models" / "Bilge-embedding-1B" / ".cache" / "huggingface" / "download" / "config.json.metadata"
    if meta.exists():
        got = meta.read_text(encoding="utf-8").splitlines()[0].strip()
        assert got == REV["bilge"], f"Bilge revizyonu beklenenden farkli: {got}"
LOG = {}
docs=[json.loads(l) for l in open(ROOT/"data"/"corpus.jsonl",encoding="utf-8")]; qs=[json.loads(l) for l in open(ROOT/"queries"/"queries.jsonl",encoding="utf-8")]
texts=[d["gomme_metni"] for d in docs]; mad=[d["madde_id"] for d in docs]
def rank(sc):
    o=np.argsort(-sc, kind="stable"); seen=set(); r=[]
    for i in o:
        if mad[i] not in seen: seen.add(mad[i]); r.append(mad[i])
    return r
def ev(Q,D):
    r1=r5=mrr=0
    for q,qe in zip(qs,Q):
        rk=rank((qe@D.T)); g=set(q["gold"]); p=next((i for i,m in enumerate(rk) if m in g),None)
        if p is not None: r1+=p<1; r5+=p<5; mrr+=1/(p+1)
    n=len(qs); return round(r1/n,3), round(r5/n,3), round(mrr/n,3)
def norm(x): x=x.float(); return torch.nn.functional.normalize(x,dim=1).cpu().numpy()
_check_bilge(ROOT)
b=SentenceTransformer(str(ROOT/"models"/"Bilge-embedding-1B"),device="cuda",trust_remote_code=True,model_kwargs={"torch_dtype":torch.bfloat16})
# isinma + dogru indeks suresi (2. kosu)
b.encode_document(texts[:32],convert_to_tensor=True,batch_size=8,show_progress_bar=False)
torch.cuda.synchronize(); t=time.perf_counter(); D=norm(b.encode_document(texts,convert_to_tensor=True,batch_size=8,show_progress_bar=False)); torch.cuda.synchronize(); print("Bilge indeks s (isinmis):", round(time.perf_counter()-t,2))
Qp=norm(b.encode_query([q["query"] for q in qs],convert_to_tensor=True,batch_size=16,show_progress_bar=False))
LOG["bilge_resmi_onek"]=ev(Qp,D); print("Bilge resmi onek (R@1,R@5,MRR):", LOG["bilge_resmi_onek"])
Qn=norm(b.encode([q["query"] for q in qs],convert_to_tensor=True,batch_size=16,show_progress_bar=False))
Dn=norm(b.encode(texts,convert_to_tensor=True,batch_size=8,show_progress_bar=False))
LOG["bilge_onek_yok"]=ev(Qn,Dn); LOG["bilge_sorgu_onekli_belge_duz"]=ev(Qp,Dn); print("Bilge onek YOK (duz encode):", LOG["bilge_onek_yok"]); print("Bilge sorgu onekli, belge duz encode:", LOG["bilge_sorgu_onekli_belge_duz"])
Qb=norm(b.encode([q["query"] for q in qs],prompt_name="sts",convert_to_tensor=True,batch_size=16,show_progress_bar=False))
LOG["bilge_sts_oneki_iki_taraf"]=ev(Qb, norm(b.encode(texts,prompt_name="sts",convert_to_tensor=True,batch_size=8,show_progress_bar=False))); print("(kontrol) iki tarafa da sts oneki:", LOG["bilge_sts_oneki_iki_taraf"])
del b; torch.cuda.empty_cache()
m=SentenceTransformer("BAAI/bge-m3",device="cuda",revision=REV["bge-m3"],model_kwargs={"torch_dtype":torch.float16})
m.encode(texts[:32],convert_to_tensor=True,batch_size=16,show_progress_bar=False)
torch.cuda.synchronize(); t=time.perf_counter(); Dm=norm(m.encode(texts,convert_to_tensor=True,batch_size=16,show_progress_bar=False)); torch.cuda.synchronize(); print("BGE-M3 indeks s (isinmis):", round(time.perf_counter()-t,2))
LOG["bge_m3_dogrulama"]=ev(norm(m.encode([q["query"] for q in qs],convert_to_tensor=True,batch_size=16,show_progress_bar=False)),Dm); print("BGE-M3 (dogrulama):", LOG["bge_m3_dogrulama"])
(ROOT/"results"/"ablation_bilge.json").write_text(json.dumps({"alanlar":"(recall@1, recall@5, mrr), siki gold, 158 sorgu","sonuclar":LOG}, ensure_ascii=False, indent=1), encoding="utf-8")
