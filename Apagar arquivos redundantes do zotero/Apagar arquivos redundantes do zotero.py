#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dedup seguro de PDFs em pasta Zotero.

Flags:
  (nenhuma)             -> SIMULAÇÃO: só mostra o relatório, não apaga nada.
  --apply               -> apaga de verdade os duplicados byte-a-byte.
  --force-conflicts     -> mostra (e, com --apply, permite apagar) também os
                           arquivos com nome parecido mas CONTEÚDO DIFERENTE.
  --apply --force-conflicts
                        -> pede confirmação digitada ("APAGAR") e apaga tudo.
  --yes                 -> pula o prompt de confirmação (use com MUITO cuidado).
  --folder "..."        -> outra pasta.
  --max-suffix N        -> maior sufixo tratado como duplicata (padrão 99).

Exemplos:
  python dedup_zotero.py
  python dedup_zotero.py --apply
  python dedup_zotero.py --apply --force-conflicts
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

DEFAULT_FOLDER = r"G:\Meu Drive\Zotero_Files"
SUFFIX_RE = re.compile(r"^(?P<base>.*\S)\s+(?P<num>\d+)$")


def split_suffix(stem: str):
    """Retorna (base, num). Se não houver sufixo ' N', retorna (stem, -1)."""
    m = SUFFIX_RE.match(stem)
    if m:
        return m.group("base"), int(m.group("num"))
    return stem, -1


def sha256(path: Path, chunk_size: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Remove PDFs duplicados (Nome.pdf vs Nome N.pdf).")
    ap.add_argument("--folder", default=DEFAULT_FOLDER, help="Pasta alvo (padrão: %(default)s)")
    ap.add_argument("--apply", action="store_true",
                    help="Apaga de verdade. Sem esta flag, apenas simula (dry-run).")
    ap.add_argument("--max-suffix", type=int, default=99,
                    help="Maior sufixo numérico tratado como duplicata Zotero (padrão: 99).")
    ap.add_argument("--force-conflicts", action="store_true",
                    help="Permite apagar arquivos com nome parecido mas CONTEÚDO DIFERENTE "
                         "(requer confirmação digitada; combine com --apply).")
    ap.add_argument("--yes", action="store_true",
                    help="Não pede confirmação do --force-conflicts (perigoso).")
    args = ap.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"ERRO: pasta não encontrada: {folder}", file=sys.stderr)
        return 1

    pdfs = sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() == ".pdf" and not p.name.startswith(".")
    )
    print(f"Analisando {len(pdfs)} PDF(s) em: {folder}\n")
    if not pdfs:
        return 0

    stem_index = {}
    info = {}
    for p in pdfs:
        stem_index[p.stem.lower()] = p
        info[p] = split_suffix(p.stem)

    hash_cache = {}

    def h(p: Path) -> str:
        if p not in hash_cache:
            hash_cache[p] = sha256(p)
        return hash_cache[p]

    delete_set = set()

    def find_parent(p: Path):
        base, num = info[p]
        if num < 0 or num > args.max_suffix:
            return None, None
        candidates = []
        q = stem_index.get(base.lower())
        if q is not None and q is not p:
            candidates.append((q, -1))
        for k in range(1, num):
            q = stem_index.get(f"{base} {k}".lower())
            if q is not None and q is not p:
                candidates.append((q, k))
        if not candidates:
            return None, None
        hp = h(p)
        best, best_num = None, None
        for q, q_num in candidates:
            if q in delete_set:
                continue
            if h(q) != hp:
                continue
            if best_num is None or q_num < best_num:
                best, best_num = q, q_num
        return best, best_num

    to_delete = []
    conflicts = []

    for p in pdfs:
        parent, _ = find_parent(p)
        if parent is not None:
            to_delete.append((p, parent))
            delete_set.add(p)
        else:
            base, num = info[p]
            if num < 0 or num > args.max_suffix:
                continue
            hp = None
            q = stem_index.get(base.lower())
            suspects = [(q, -1)] if (q is not None and q is not p) else []
            for k in range(1, num):
                q = stem_index.get(f"{base} {k}".lower())
                if q is not None and q is not p:
                    suspects.append((q, k))
            for q, _ in suspects:
                if hp is None:
                    hp = h(p)
                if h(q) != hp:
                    conflicts.append((p, q))

    # ---------- Relatório: duplicados seguros ----------
    total_bytes = 0
    if to_delete:
        print(f"=== {len(to_delete)} arquivo(s) a apagar (cópia byte-a-byte idêntica) ===\n")
        for dup, parent in to_delete:
            try:
                total_bytes += dup.stat().st_size
            except OSError:
                pass
            print(f"  APAGAR: {dup.name}")
            print(f"  manter: {parent.name}\n")
        print(f"Espaço a liberar: {total_bytes/1024/1024:.2f} MB\n")
    else:
        print("Nenhum duplicado (conteúdo idêntico) encontrado.\n")

    # ---------- Relatório: conflitos ----------
    if conflicts:
        seen = set()
        uniq = []
        for a, b in conflicts:
            key = tuple(sorted((a.name.lower(), b.name.lower())))
            if key not in seen:
                seen.add(key)
                uniq.append((a, b))
        print(f"=== {len(uniq)} par(es) com nome parecido mas CONTEÚDO DIFERENTE ===\n")
        for a, b in uniq:
            print(f"  {a.name}")
            print(f"  {b.name}\n")
        if not args.force_conflicts:
            print("Revise manualmente esses casos se quiser.")
            print("Para apagar esses também, use: --force-conflicts (com --apply).\n")

    # ---------- Modo forçado para conflitos ----------
    if args.force_conflicts and conflicts:
        conflict_map = {}
        for p, q in conflicts:
            if p not in conflict_map:
                conflict_map[p] = q  # primeiro candidato = base ou menor sufixo
        keep_files = set(conflict_map.values())
        forced = {p: q for p, q in conflict_map.items() if p not in keep_files}

        if forced:
            print("=" * 70)
            print("⚠️  MODO FORÇADO (--force-conflicts)")
            print(f"    {len(forced)} arquivo(s) com CONTEÚDO DIFERENTE do 'pai'")
            print("    serão apagados. Isso PODE causar perda de dados!")
            print("    Recomendado: faça backup da pasta antes.")
            print("=" * 70)
            for p, q in forced.items():
                print(f"  APAGAR: {p.name}")
                print(f"  manter: {q.name}\n")

            if args.apply:
                if args.yes:
                    confirm = True
                    print("(--yes) Confirmação automática.\n")
                else:
                    try:
                        resp = input("Digite EXATAMENTE 'APAGAR' para confirmar: ").strip()
                        confirm = (resp == "APAGAR")
                    except (EOFError, KeyboardInterrupt):
                        confirm = False
                        print()

                if confirm:
                    added = 0
                    for p, q in forced.items():
                        if p not in delete_set:
                            to_delete.append((p, q))
                            delete_set.add(p)
                            added += 1
                    print(f"\n{added} arquivo(s) de conflito adicionado(s) à exclusão.\n")
                else:
                    print("Confirmação negada. Arquivos com conteúdo diferente serão MANTIDOS.\n")

    # ---------- Nada a fazer? ----------
    if not to_delete:
        if conflicts and not args.force_conflicts:
            print("Nenhum duplicado seguro a apagar (há conflitos — veja acima).")
            print("Use --force-conflicts para ver a opção de apagar os conflitos.")
        else:
            print("Nada a apagar.")
        return 0

    if not args.apply:
        print("Modo SIMULAÇÃO: nada foi apagado.")
        print("Rode com --apply para apagar de verdade.")
        return 0

    # ---------- Exclusão ----------
    ok, fail = 0, 0
    for dup, _ in to_delete:
        try:
            dup.unlink()
            ok += 1
            print(f"Apagado: {dup.name}")
        except OSError as e:
            fail += 1
            print(f"ERRO ao apagar {dup.name}: {e}", file=sys.stderr)

    print(f"\n{ok}/{len(to_delete)} arquivo(s) apagado(s), {fail} falha(s).")
    return 0 if fail == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
