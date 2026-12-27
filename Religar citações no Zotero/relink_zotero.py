import sqlite3, zipfile, re, os, shutil, unicodedata

DB = r"C:\Users\Rafa\Zotero\zotero.sqlite"
DOCX = r"C:\Users\Rafa\OneDrive\Documentos\Artigo TCC Docente\Educação Matemática em Debate\2 Revisão\Artigo com zotero no modelo da EMD - igual ao submetido.docx"
USER_ID = "12007494"

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

con = sqlite3.connect(f"file:{DB}?mode=ro&immutable=1", uri=True)
rows = con.execute("""
SELECT i.key, v.value FROM items i
JOIN itemData d ON d.itemID = i.itemID
JOIN fields f ON f.fieldID = d.fieldID AND f.fieldName = 'title'
JOIN itemDataValues v ON v.valueID = d.valueID
WHERE i.libraryID = 1
""").fetchall()
extra = {}
for key, fname, val in con.execute("""
SELECT i.key, f.fieldName, v.value FROM items i
JOIN itemData d ON d.itemID = i.itemID
JOIN fields f ON f.fieldID = d.fieldID AND f.fieldName IN ('volume','series')
JOIN itemDataValues v ON v.valueID = d.valueID
WHERE i.libraryID = 1
"""):
    extra.setdefault(key, {})[fname] = str(val)
authors = {}
for key, last in con.execute("""
SELECT i.key, c.lastName FROM items i
JOIN itemCreators ic ON ic.itemID = i.itemID
JOIN creators c ON c.creatorID = ic.creatorID
WHERE i.libraryID = 1
"""):
    authors.setdefault(key, set()).add(norm(last))
con.close()
by_title = {}
for key, title in rows:
    by_title.setdefault(norm(title), []).append(key)
print(f"Biblioteca: {len(rows)} itens com titulo")

zin = zipfile.ZipFile(DOCX)
xml = zin.read("word/document.xml").decode("utf-8")
instr = "".join(re.findall(r"<w:instrText[^>]*>(.*?)</w:instrText>", xml, re.S)).replace("&quot;", '"')

# Map each local key to the synced key with the same title
mapping, unmapped = {"9VFW5CVP": "XRHJXXZI"}, []  # CGI/Cetic.br confirmado na biblioteca
for m in re.finditer(r'"uris":\["http://zotero.org/users/local/[^"]+/items/([A-Z0-9]+)"\]', instr):
    local_key = m.group(1)
    if local_key in mapping or local_key in unmapped:
        continue
    seg = instr[m.end():m.end() + 4000]
    t = re.search(r'"title":"((?:[^"\\]|\\.)*)"', seg)
    title = t.group(1) if t else ""
    try:
        import json
        title = json.loads('"' + title + '"')
    except Exception:
        pass
    cands = by_title.get(norm(title), [])
    if not cands:
        nt = norm(title)
        fuzzy = [k for t2, ks in by_title.items() for k in ks
                 if nt.startswith(t2) or t2.startswith(nt) or
                 len(set(nt.split()) & set(t2.split())) >= max(3, int(0.7 * len(set(nt.split()))))]
        surnames = {norm(x) for x in re.findall(r'"family":"([^"]+)"', seg)}
        fuzzy = [k for k in fuzzy if surnames & authors.get(k, set())] or fuzzy
        if len(fuzzy) == 1:
            cands = fuzzy
    if len(cands) > 1:
        vol = re.search(r'"volume":"([^"]+)"', seg)
        surnames = {norm(x) for x in re.findall(r'"family":"([^"]+)"', seg)}
        scored = []
        for c in cands:
            score = 0
            if vol and extra.get(c, {}).get('volume') == vol.group(1):
                score += 2
            if surnames & authors.get(c, set()):
                score += 2
            scored.append((score, c))
        scored.sort(reverse=True)
        if scored and scored[0][0] > 0 and (len(scored) == 1 or scored[0][0] > scored[1][0]):
            cands = [scored[0][1]]
    if len(cands) == 1:
        mapping[local_key] = cands[0]
        print(f"OK  {local_key} -> {cands[0]}  {title[:60]}")
    else:
        unmapped.append(local_key)
        print(f"??  {local_key} candidatos={cands}  {title[:60]}")

if unmapped:
    print("\nNAO MAPEADOS:", unmapped)
    for key, title in rows:
        if any(w in norm(title) for w in ("cetic", "conectividade", "tic educacao", "internet pelos alunos")):
            print("CANDIDATO NA BIBLIOTECA:", key, title)
    print("Nada foi alterado. Me mande esta saida.")
    raise SystemExit(1)

new_xml = xml
for local_key, sync_key in mapping.items():
    new_xml = new_xml.replace(
        f"http://zotero.org/users/local/fscMJg0p/items/{local_key}",
        f"http://zotero.org/users/{USER_ID}/items/{sync_key}",
    )
print("Citacoes locais restantes:", new_xml.count("users/local/"))

backup = DOCX.replace(".docx", " - backup antes relink.docx")
shutil.copy2(DOCX, backup)
tmp = DOCX + ".tmp"
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            data = new_xml.encode("utf-8")
        zout.writestr(item, data)
zin.close()
os.replace(tmp, DOCX)
print(f"\nPronto: {len(mapping)} itens religados. Backup em: {backup}")
print("Abra o documento no Word e clique em Zotero > Refresh.")
