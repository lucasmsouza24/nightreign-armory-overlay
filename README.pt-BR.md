# Nightreign Armory Overlay

Overlay nativo de Linux/Wayland para Elden Ring: Nightreign. Ele captura a janela do jogo pelo KWin, lê o nome da arma selecionada no inventário e mostra o scaling e se a arma combina com o Nightfarer.

O app não injeta no jogo e não escreve na pasta do Nightreign. A leitura de `regulation.bin`, dos arquivos `data*.bhd`/`data*.bdt` e da DLL Oodle do jogo é só leitura.

Este projeto não é oficial e não é afiliado à FromSoftware nem à Bandai Namco. O repositório contém código, testes e documentação. Nomes, IDs e scalings saem da instalação local de quem joga.

Documentação em inglês: [README.md](README.md).  
Guia para contribuir: [CONTRIBUTING.pt-BR.md](CONTRIBUTING.pt-BR.md).

## Requisitos

- KDE Plasma em Wayland
- Nightreign em **janela sem borda**, 1920x1080
- Idioma do jogo igual ao do overlay: inglês por padrão, português se for escolhido

Na v1 o overlay precisa da janela sem borda para o KWin deixar o ícone visível em cima do jogo. Item no chão, baú e loja ficam de fora.

## Instalação

Baixe os arquivos da [release mais recente no GitHub](https://github.com/lucasmsouza24/nightreign-armory-overlay/releases/latest).

### Pacote Arch / CachyOS

Instale o pacote da release:

```bash
sudo pacman -U nightreign-armory-overlay-*.pkg.tar.zst
```

A partir de um clone deste repositório:

```bash
cd packaging/arch
makepkg -si
```

O `pacman` instala Wine, Tesseract e as bibliotecas Python. Depois disso, abra **Nightreign Armory Overlay** pelo menu do Plasma.

### AppImage

Baixe `NightreignArmoryOverlay-x86_64.AppImage` da release e então:

```bash
chmod +x NightreignArmoryOverlay-x86_64.AppImage && ./NightreignArmoryOverlay-x86_64.AppImage
```

O AppImage da release é gerado no GitHub Actions com Ubuntu 24.04. Ele já inclui Python, Tesseract, os dados de OCR e as bibliotecas que esses binários empacotados precisam. Ele usa o Wine do sistema, ou o Wine que vem com o Proton da Steam. O sistema ainda precisa de KDE Plasma 6 em Wayland, KWin e `qdbus6`. Se o Tesseract empacotado não iniciar, o painel mostra um erro em vez de tratar o inventário como vazio.

## Primeira abertura

Na primeira vez o app:

- localiza a instalação Steam do Nightreign
- gera `~/.cache/nightreign-armory-overlay/<lang>/armaments.json` e `characters.json`
- prepara os dados de OCR se ainda não estiverem disponíveis

Se o cache estiver vazio, o app baixa os dados treinados do Tesseract e as definições do Paramdex para `~/.cache/nightreign-armory-overlay/`. Cada download usa uma revisão pinada, timeout de 60 segundos e conferência SHA-256. Se o hash não bater, o arquivo é descartado e a preparação mostra um erro.

O Wine, ou o Wine que vem com o Proton da Steam, serve só para ler o catálogo local. O overlay em si continua nativo.

Uma janela de progresso aparece enquanto o catálogo é gerado. Nas aberturas seguintes o overlay sobe direto.

O inglês é o padrão. O idioma pode ser trocado no painel do overlay. A escolha fica salva em `~/.config/nightreign-armory.json`.

1. Abra o Nightreign pela Steam.
2. Abra o overlay pelo menu do Plasma ou pelo AppImage.
3. Escolha o Nightfarer no painel. A escolha fica salva para a próxima abertura.
4. Abra o inventário e selecione uma arma.
5. Para mudar o cartão de lugar, clique em **Mover overlay**, arraste o cartão e depois em **Concluir movimento** ou aperte Escape. **Redefinir posição** volta ao lugar padrão. O lugar escolhido fica salvo em `~/.config/nightreign-armory.json`. Durante o movimento, só o cartão recebe o mouse, então o painel e as outras janelas continuam utilizáveis.

O overlay grava regras de janela em `~/.config/kwinrulesrc` para ficar acima do jogo. O painel **Nightreign Armory** permanece na barra de tarefas e no Alt+Tab, então dá para minimizá-lo e restaurá-lo por ali. Fechar o painel encerra o overlay. A janela com o texto do inventário continua fora da barra e do alternador de janelas.

Enquanto está aberto, o overlay captura a janela do Nightreign, recorta o nome do inventário e a região do Nightfarer, lê esses recortes com o Tesseract e compara o resultado com o catálogo local.

Se o jogo não estiver na biblioteca padrão da Steam:

```bash
export NIGHTREIGN_GAME_DIR="/caminho/para/ELDEN RING NIGHTREIGN/Game"
```

Overrides opcionais:

- `NIGHTREIGN_WINE`: binário do Wine, usado só para ler o catálogo local
- `NIGHTREIGN_TESSERACT`: binário do Tesseract
- `NIGHTREIGN_OODLE_HELPER`: `oodledec.exe` empacotado

## Ferramentas de linha de comando

```bash
uv run nightreign-armory --rebuild-catalog
uv run nightreign-armory --ocr-image inventory.png --character Selvagem
uv run nightreign-armory --capture-proof /tmp/nightreign-proof.png
```

`--ocr-image` lê um screenshot salvo do inventário. `--capture-proof` captura a janela atual do Nightreign e grava a imagem inteira no caminho informado.

## O que aparece

- Nome lido da arma, em destaque
- Tipo
- Marca de combinação com o personagem, em verde, amarelo ou vermelho
- Scaling: For, Des, Int, Fé, Arc no português; STR, DEX, INT, FAI, ARC no inglês. Cada atributo fica verde com um `+` quando a arma e o Nightfarer estão em B ou melhor, vermelho com um `-` quando a arma escala em C ou melhor num atributo D ou E do Nightfarer, e branco nos outros casos. Um `·` indica que a arma não escala naquele atributo. Os sinais `+`, `-` e `·` continuam visíveis sem depender da cor.

O overlay desenha esse cartão logo acima do painel da arma no inventário, para o nome original do jogo continuar visível, com a fonte Noto Sans empacotada. Cada atributo de scaling fica espaçado. O cartão pode ser movido pelo painel de controle, e esse lugar volta na próxima abertura. O painel de controle usa o mesmo fundo escuro e o mesmo texto creme, e fica um pouco acima da barra de tarefas do Plasma.

## Desenvolvimento

O passo a passo completo, com pacotes do sistema e notas dos testes, está em [CONTRIBUTING.pt-BR.md](CONTRIBUTING.pt-BR.md).

Instale o [uv](https://docs.astral.sh/uv/) e, na raiz do repositório:

```bash
uv sync
source .venv/bin/activate
```

Rodar os testes:

```bash
uv run pytest
uv run coverage run -m pytest
uv run coverage report -m
```

Abrir o overlay a partir do código:

```bash
uv run nightreign-armory --character Wylder
uv run nightreign-armory --lang pt --character Selvagem
uv run nightreign-armory --rebuild-catalog
```

Gerar o AppImage localmente:

```bash
bash packaging/appimage/build.sh
bash packaging/appimage/smoke.sh
```

O build local serve para desenvolvimento. O AppImage publicado sai do workflow do GitHub Actions no Ubuntu 24.04. Pull requests geram um artefato do workflow; a GitHub Release continua manual, e só então o AppImage é anexado a essa release.

## Licença

O código deste repositório está sob a licença MIT. Os trained data do Tesseract seguem a Apache 2.0; veja `NOTICE`.
