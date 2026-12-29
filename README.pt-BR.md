# Nightreign Armory Overlay

Overlay nativo de Linux/Wayland para Elden Ring: Nightreign. Ele captura a janela do jogo pelo KWin, lê o nome da arma selecionada no inventário e mostra o scaling e se a arma combina com o Nightfarer.

O app não injeta no jogo e não escreve na pasta do Nightreign. A leitura de `regulation.bin`, dos arquivos `data*.bhd`/`data*.bdt` e da DLL Oodle do jogo é só leitura.

Este projeto não é oficial e não é afiliado à FromSoftware nem à Bandai Namco. O repositório contém código, testes e documentação. Nomes, IDs e scalings saem da instalação local de quem joga.

Documentação em inglês: [README.md](README.md).

## Requisitos

- KDE Plasma em Wayland
- Nightreign em **janela sem borda**, 1920x1080
- Idioma do jogo igual ao do overlay: inglês por padrão, português se for escolhido
- Tesseract OCR
- Wine, para carregar `Game/oo2core_9_win64.dll`
- clang e lld, para gerar o leitor Oodle local
- Python 3.11+, PyQt6, Pillow, numpy, pycryptodome, zstandard

Na v1 o overlay precisa da janela sem borda para o KWin deixar o ícone visível em cima do jogo. Item no chão, baú e loja ficam de fora.

## Como abrir

```bash
PYTHONPATH=src python3 -m nightreign_armory --character Wylder
```

O inglês é o padrão. Para usar português na interface, no OCR e nos nomes do jogo:

```bash
PYTHONPATH=src python3 -m nightreign_armory --lang pt --character Selvagem
```

O idioma também pode ser trocado no painel do overlay. A escolha fica salva em `~/.config/nightreign-armory.json`.

Na primeira execução o app:

- localiza a instalação Steam do Nightreign
- gera `~/.cache/nightreign-armory-overlay/<lang>/armaments.json` e `characters.json`
- baixa o trained data do Tesseract correspondente (`eng.traineddata` ou `por.traineddata`) para `~/.cache/nightreign-armory-overlay/tessdata/`

Se o jogo atualizar, o catálogo é gerado de novo. Para forçar:

```bash
PYTHONPATH=src python3 -m nightreign_armory --rebuild-catalog
```

Prova de captura, sem o overlay:

```bash
PYTHONPATH=src python3 -m nightreign_armory --capture-proof /tmp/nightreign-armory-proof.png
```

1. Abra o Nightreign pela Steam.
2. Abra o overlay.
3. Escolha o Nightfarer no painel. A escolha fica salva para a próxima abertura.
4. Abra o inventário e selecione uma arma.

O overlay grava regras de janela em `~/.config/kwinrulesrc` para ficar acima do jogo.

## O que aparece

- Nome lido da arma
- Tipo
- Scaling: For, Des, Int, Fé, Arc no português; STR, DEX, INT, FAI, ARC no inglês
- Marca de combinação com o personagem

## Licença

O código deste repositório está sob a licença MIT. Os trained data do Tesseract são baixados em tempo de execução e seguem a Apache 2.0; veja `NOTICE`.
