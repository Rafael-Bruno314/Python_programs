import os

# ============================================================
# CONFIGURAÇÃO DE THREADS (deve vir ANTES do import do faster-whisper)
# i7-3537U: 2 núcleos físicos / 4 threads lógicas.
# ============================================================
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["MKL_NUM_THREADS"] = "2"
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import time
from pathlib import Path
from faster_whisper import WhisperModel

# ============================================================
# CONFIGURAÇÕES
# ============================================================
PASTA_ENTRADA = r"G:\Meu Drive\Mastering the art of science publication\Supp"

# Extensões reconhecidas (áudio + vídeo)
EXTENSOES = {
    ".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".wmv",  # vídeo
    ".mp3", ".m4a", ".wav", ".flac", ".ogg", ".aac", ".opus", # áudio
}

MODELO = "tiny.en"        # .en = só inglês e mais rápido
CPU_THREADS = 2
RECURSIVO = True          # True = varre também subpastas
PULAR_EXISTENTES = True   # True = não retranscreve se já houver .txt
# ============================================================

pasta = Path(PASTA_ENTRADA)
if not pasta.is_dir():
    raise NotADirectoryError(f"Pasta não encontrada: {pasta}")

# ---------- Descobre os arquivos ----------
padrao = "**/*" if RECURSIVO else "*"
arquivos = sorted(
    p for p in pasta.glob(padrao)
    if p.is_file() and p.suffix.lower() in EXTENSOES
)

if not arquivos:
    print(f"Nenhum arquivo de áudio/vídeo encontrado em: {pasta}")
    raise SystemExit

# ---------- Filtra os já transcritos ----------
if PULAR_EXISTENTES:
    pendentes = [f for f in arquivos if not f.with_suffix(".txt").exists()]
    pulados = len(arquivos) - len(pendentes)
else:
    pendentes = arquivos
    pulados = 0

print("=" * 60)
print(f"Pasta          : {pasta}")
print(f"Total de mídias: {len(arquivos)}")
if pulados:
    print(f"Já transcritas : {pulados} (serão puladas)")
print(f"A transcrever  : {len(pendentes)}")
print("=" * 60)

if not pendentes:
    print("Nada a fazer. Tudo já foi transcrito.")
    raise SystemExit

# ---------- Carrega o modelo UMA vez só ----------
print("Carregando modelo na RAM...")
t0 = time.time()
model = WhisperModel(
    MODELO,
    device="cpu",
    compute_type="int8",
    cpu_threads=CPU_THREADS,
)
print(f"Modelo carregado em {time.time() - t0:.2f}s")
print("=" * 60)

language = "en" if MODELO.endswith(".en") else None

# ---------- Loop principal ----------
tudo_inicio = time.time()
erros = []
processados = 0

for idx, arquivo in enumerate(pendentes, start=1):
    saida = arquivo.with_suffix(".txt")
    print(f"\n[{idx}/{len(pendentes)}] {arquivo.relative_to(pasta)}")
    print(f"  -> {saida.name}")

    try:
        t1 = time.time()
        segments, info = model.transcribe(
            str(arquivo),
            language=language,
            beam_size=1,
            best_of=1,
            temperature=[0.0],
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
        )

        linhas = 0
        with open(saida, "w", encoding="utf-8") as f:
            for segment in segments:
                texto = segment.text.strip()
                if not texto:
                    continue
                f.write(texto + "\n")
                linhas += 1

        dt = time.time() - t1
        dur = info.duration
        vel = dur / dt if dt > 0 else 0
        print(f"  OK | áudio {dur/60:.2f} min | levou {dt/60:.2f} min "
              f"| ~{vel:.2f}x tempo real | {linhas} linhas")
        processados += 1

    except Exception as e:
        # Não deixa o batch inteiro morrer por causa de 1 arquivo
        print(f"  ERRO: {type(e).__name__}: {e}")
        erros.append((arquivo, str(e)))

# ---------- Resumo final ----------
tempo_total = time.time() - tudo_inicio
print("\n" + "=" * 60)
print("BATCH FINALIZADO")
print(f"Processados com sucesso: {processados}/{len(pendentes)}")
print(f"Tempo total            : {tempo_total/60:.2f} min")

if erros:
    print(f"\nFalhas ({len(erros)}):")
    for arq, msg in erros:
        print(f"  - {arq.name}: {msg}")
print("=" * 60)
