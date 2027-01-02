# Como contribuir

Este guia é para quem quiser alterar o overlay, rodar a partir do código ou adicionar testes. Versão em inglês: [CONTRIBUTING.md](CONTRIBUTING.md).

O repositório usa [uv](https://docs.astral.sh/uv/) e Python 3.14. O lockfile é o `uv.lock`. No desenvolvimento, não instale o projeto com o `pip` do sistema.

## O que você precisa

### Sempre

- Git
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Compilador C e os headers usados para gerar o PyGObject

No Arch / CachyOS:

```bash
sudo pacman -S --needed uv base-devel cairo gobject-introspection pkgconf
```

No Debian / Ubuntu:

```bash
sudo apt install build-essential libcairo2-dev libgirepository-2.0-dev pkg-config
```

Se `libgirepository-2.0-dev` não existir, instale `libgirepository1.0-dev`.

O uv lê `.python-version` e usa Python 3.14. Se esse interpretador não estiver instalado, o uv pode baixá-lo.

### Para abrir o overlay

Os testes automáticos não precisam do jogo. Abrir o overlay precisa:

- KDE Plasma em Wayland
- Nightreign em janela sem borda, 1920x1080
- Tesseract OCR
- Wine, ou o Wine que vem com o Proton da Steam
- Idioma do jogo igual ao do overlay

### Para recompilar o leitor Oodle empacotado

Só é necessário ao alterar `src/nightreign_armory/oodledec.c`:

```bash
sudo pacman -S --needed clang lld wine
bash packaging/build-oodle-helper.sh
```

## Instalar o ambiente

```bash
git clone https://github.com/lucasmsouza24/nightreign-armory-overlay.git
cd nightreign-armory-overlay
uv sync
```

O `uv sync` cria `.venv`, instala o app e as ferramentas de desenvolvimento (`pytest` e `coverage`).

Ative o ambiente se quiser uma sessão normal de shell:

```bash
source .venv/bin/activate
```

Saia com `deactivate`. Também dá para pular a ativação e prefixar os comandos com `uv run`.

## Rodar os testes

A suíte precisa passar sem o Nightreign instalado. Dois testes ao vivo do catálogo só rodam quando o jogo é encontrado; senão o pytest os pula.

```bash
uv run pytest
```

Variações úteis:

```bash
uv run pytest tests/test_catalog.py
uv run pytest tests/test_recommend.py::test_fixture_greatsword_matches_wylder
uv run pytest -k scaling
```

Cobertura:

```bash
uv run coverage run -m pytest
uv run coverage report -m
```

Os testes não gravam `~/.config/nightreign-armory.json` nem `~/.config/kwinrulesrc`. O posicionamento da janela do overlay e a captura real do KWin continuam manuais.

## Abrir o overlay a partir do código

```bash
uv run nightreign-armory
uv run nightreign-armory --lang pt --character Selvagem
uv run nightreign-armory --rebuild-catalog
uv run nightreign-armory --ocr-image inventory.png --character Selvagem
uv run nightreign-armory --capture-proof /tmp/nightreign-proof.png
```

Forma equivalente pelo módulo:

```bash
uv run python -m nightreign_armory --character Wylder
```

O inglês é o padrão. `--lang` aceita `en` ou `pt` e salva a escolha. `--ocr-image` lê um screenshot salvo do inventário. `--capture-proof` captura a janela atual do Nightreign e grava a imagem inteira no caminho informado.

Enquanto o overlay está aberto, ele captura a janela do Nightreign, recorta o nome do inventário e a região do Nightfarer, lê esses recortes com o Tesseract e compara o resultado com o catálogo local. O Wine serve só para montar esse catálogo.

Se o jogo não estiver na biblioteca padrão da Steam:

```bash
export NIGHTREIGN_GAME_DIR="/caminho/para/ELDEN RING NIGHTREIGN/Game"
```

Outros overrides opcionais:

- `NIGHTREIGN_WINE`: binário do Wine, usado só para ler o catálogo local
- `NIGHTREIGN_TESSERACT`: binário do Tesseract
- `NIGHTREIGN_OODLE_HELPER`: `oodledec.exe` empacotado

O catálogo local e os dados de OCR ficam em `~/.cache/nightreign-armory-overlay/`. O Nightfarer e o idioma salvos ficam em `~/.config/nightreign-armory.json`.

Na primeira abertura, ou quando esse cache estiver vazio, o app baixa os dados treinados do Tesseract e as definições do Paramdex para o mesmo cache. Cada download usa uma revisão pinada, timeout de 60 segundos e conferência SHA-256. Um hash diferente apaga o arquivo e faz a preparação falhar.

## Organização

- `src/nightreign_armory/`: código da aplicação
- `src/nightreign_armory/fonts/`: arquivos Noto Sans empacotados usados pelo overlay
- `tests/`: testes unitários e fixtures JSON
- `packaging/`: pacote Arch, AppImage e build do leitor Oodle
- `.github/workflows/appimage.yml`: build de CI do AppImage portátil
- `pyproject.toml`, `.python-version`, `uv.lock`: ambiente e dependências

## Regras de desenvolvimento

- Use boas práticas de programação: funções pequenas, erros claros e os módulos que já existem.
- Proteja a segurança e a privacidade de quem usa o app. Leia o jogo; não escreva nele, não injete e não colete dado extra.
- Considere a performance em execução. Extração de catálogo e downloads ficam fora do loop do overlay.
- Documente cada funcionalidade implementada nos README e guias em inglês e português.
- Para cada funcionalidade ou correção, adicione testes dos cenários principais, mantenha os testes anteriores passando e preserve uma cobertura decente. Rode `uv run pytest` e `uv run coverage report -m`.

## Antes de abrir um pull request

1. Mantenha o Nightreign vanilla. Não adicione escrita na pasta do jogo, injeção ou mods.
2. Rode `uv run pytest` e confira a cobertura.
3. Adicione ou atualize testes do comportamento novo e dos casos de falha que podem quebrá-lo.
4. Atualize `README.md`, `README.pt-BR.md` e estes guias quando o comportamento ou a instalação mudarem.
5. Não faça commit de `.venv/`, JSON de catálogo extraído do jogo ou `oodledec.exe`.

## AppImage

`bash packaging/appimage/build.sh` baixa um Python 3.14 standalone pinado, instala as dependências do `uv.lock` e empacota o Tesseract e os plugins Qt Wayland. A máquina de build precisa de `uv`, Tesseract, `clang`, `lld` e Wine. No Ubuntu, instale também `libwine-dev` para o leitor Oodle ligar contra `libkernel32.a`, além de `libgirepository-2.0-dev` e `libcairo2-dev`, porque PyGObject e pycairo são compilados a partir do código-fonte, e `gir1.2-glib-2.0` para o build copiar os typelibs do GLib, incluindo GModule, GioUnix e GLibUnix. `bash packaging/appimage/smoke.sh` confere se as bibliotecas do AppDir resolvem dentro do AppImage, se o Tesseract empacotado inicia e se o AppImage importa PyQt6 e GObject.

O GitHub Actions roda esse build no Ubuntu 24.04 em pull requests e pushes para `main`. Esses jobs enviam um artefato do workflow. Eles não criam uma GitHub Release. Quando você publica uma release, o mesmo workflow anexa `NightreignArmoryOverlay-x86_64.AppImage` a ela.

Um build local no CachyOS serve durante o desenvolvimento. O arquivo da página de Releases deve sair do CI.
