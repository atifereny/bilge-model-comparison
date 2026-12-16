import json, re, collections
rows=[json.loads(l) for l in open(__import__("pathlib").Path(__file__).parent/"data"/"corpus.jsonl",encoding="utf-8")]
by=collections.OrderedDict()
for r in rows: by.setdefault(r["madde_id"],[]).append(r)
bad_end=[]; bad_fikra=[]
for mid,cs in by.items():
    txt=" ".join(c["metin"] for c in cs).strip()
    if not re.search(r"[.;:)”\"'’]$", txt): bad_end.append((mid, txt[-70:]))
    nums=[int(x) for x in re.findall(r"(?:^|\s)\((\d{1,2})\)\s", txt)]
    seq=[]; 
    for n in nums:
        if not seq or n==seq[-1]+1: seq.append(n)   # sadece artan ana dizi
    if nums and nums[0]==1 or nums:
        mx=max(nums); miss=[i for i in range(1,mx+1) if i not in nums]
        if miss: bad_fikra.append((mid, miss))
print("son-karakter supheli:", len(bad_end)); [print("  ",m,"|",t) for m,t in bad_end]
print("fikra numarasi atlanmis:", len(bad_fikra)); [print("  ",m,miss) for m,miss in bad_fikra]
