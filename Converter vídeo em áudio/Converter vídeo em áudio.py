import os
from pathlib import Path
import av

# ============================================================
# CONFIGURAÇÕES
# ============================================================
PASTA_SCRIPT  = Path(__file__)
PASTA_ENTRADA = PASTA_SCRIPT / "Vídeos"          # subpasta com os .mp4
PASTA_SAIDA   = PASTA_ENTRADA / "audios_extraidos"

FORMATO_SAIDA = "mp3"           # "mp3" (compacto) ou "wav" (sem perda)
BITRATE_MP3   = "192k"          # 128k / 192k / 320k — 192k é bom p/ fala
RECURSIVO     = False           # True = olha subpastas também
APAGAR_MP4    = False           # True = só se você tiver CERTEZA
# ============================================================

PASTA_SAIDA.mkdir(parents=True, exist_ok=True)

padrao = "**/*.mp4" if RECURSIVO else "*.mp4"
videos = sorted(PASTA_ENTRADA.glob(padrao))

if not videos:
    print(f"Nenhum .mp4 encontrado em: {PASTA_ENTRADA}")
    raise SystemExit

print(f"Encontrados {len(videos)} vídeo(s). Convertendo...\n")

for i, video in enumerate(videos, 1):
    destino = PASTA_SAIDA / (video.stem + "." + FORMATO_SAIDA)

    if destino.exists():
        print(f"[{i}/{len(videos)}] Já existe, pulando: {destino.name}")
        continue

    print(f"[{i}/{len(videos)}] {video.name}  ->  {destino.name}")

    try:
        with av.open(str(video)) as entrada:
            # Pega a primeira faixa de áudio
            if not entrada.streams.audio:
                print("   AVISO: nenhuma faixa de áudio nesse arquivo. Pulando.")
                continue
            stream_audio = entrada.streams.audio[0]

            with av.open(str(destino), mode="w", format=FORMATO_SAIDA) as saida:
                out_stream = saida.add_stream(
                    "mp3" if FORMATO_SAIDA == "mp3" else "pcm_s16le",
                    rate=stream_audio.rate,
                )
                if FORMATO_SAIDA == "mp3":
                    out_stream.bit_rate = int(BITRATE_MP3.rstrip("k")) * 1000

                for frame in entrada.decode(stream_audio):
                    for packet in out_stream.encode(frame):
                        saida.mux(packet)

                # Flush final
                for packet in out_stream.encode():
                    saida.mux(packet)

        print("   OK")

        if APAGAR_MP4:
            video.unlink()
            print("   (mp4 original removido)")

    except Exception as e:
        print(f"   ERRO: {type(e).__name__}: {e}")

print("\nConcluído! Arquivos em:")
print(f"  {PASTA_SAIDA}")