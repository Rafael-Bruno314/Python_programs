# Python_programs

Personal Python utilities by [Rafael Bruno](https://github.com/Rafael-Bruno314): small scripts written to solve real, recurring tasks — compressing and converting files, handling PDFs and media, cleaning up a Zotero library, and transcribing audio and video. Each program lives in its own folder and runs on its own; there is no shared framework, just tools that earned their place by being used.

[![License: CC0-1.0](https://img.shields.io/badge/License-CC0--1.0-lightgrey.svg)](https://creativecommons.org/publicdomain/zero/1.0/)

## Academic workflow (Zotero and PDFs)

- **Apagar arquivos redundantes do zotero** — finds and removes redundant attachment files from a Zotero library.
- **Religar citações no Zotero** (`relink_zotero.py`) — repairs Word documents whose Zotero citations point to an old local library identity, relinking every citation field to the current account so the same work stops appearing as duplicate `20xxa`/`20xxb` entries.
- **Comprimir pdf** — batch-compresses PDFs to reduce file size.
- **Converter em Markdown** — converts documents to Markdown (used to feed papers into AI-assisted review workflows).
- **Tirar pdfs de subpastas** — flattens PDFs scattered across subfolders into a single folder.

## Media

- **Baixar áudios e vídeos** — downloads only the audio (`baixar só áudio.py`) or only the video (`baixar só vídeo.py`) from online media.
- **Converter vídeo em áudio** — extracts the audio track from video files.
- **Transcrever áudio e vídeos** (`transcrever.py`) — transcribes speech from audio and video files to text.
- **Manipular Vídeos** — video editing utilities: downloading YouTube videos with multiple audio tracks, compressing, splitting, and overlaying videos.

## Maintenance

- **Atualização em massa de todos os pacotes python** — updates every installed package in the environment at once.

## Notes

- Scripts were written for personal use on Windows; some contain local folder paths at the top of the file — adjust them before running.
- Output folders (downloads, converted files, extracted media) are intentionally not versioned.
- Dependencies are listed in `requirements.txt`.
