<div align="center">

# 🔔 Promo Monitor

**Receba um aviso na tela no segundo em que a promoção que você quer aparece nos seus grupos do Telegram.**

Placa-mãe, headset, placa de vídeo, cupom da Shopee… você escolhe o que quer e o preço máximo, e o app avisa.

[![Baixar para Windows](https://img.shields.io/badge/⬇_Windows-PromoMonitor.exe-7c5cff?style=for-the-badge&logo=windows)](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/releases/latest/download/PromoMonitor.exe)
[![Baixar para Linux](https://img.shields.io/badge/⬇_Linux-x86__64-7c5cff?style=for-the-badge&logo=linux&logoColor=white)](#-linux)

[![Release](https://img.shields.io/github/v/release/PedroLemosSantimaria/promo-monitor-telegram?label=versão)](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/releases/latest)
[![Testes](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/actions/workflows/tests.yml/badge.svg)](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/actions/workflows/tests.yml)
[![Licença MIT](https://img.shields.io/badge/licença-MIT-green)](LICENSE)

<img src="docs/screenshot.png" alt="Promo Monitor com avisos de promoção na tela" width="760">

</div>

---

## ✨ O que ele faz
- 👀 **Monitora todos os seus grupos e canais de promoção** do Telegram (ou só os que você escolher).
- ⚡ **Tempo real:** o Telegram entrega cada mensagem ao app no instante em que é postada, então o aviso aparece normalmente em **menos de 1 segundo**.
- 🎯 **Você escolhe o que quer**:
  - um **produto específico**, como `b550m aorus` ou `rtx 4060`
  - uma **categoria inteira**. Já vêm prontas: Placa-mãe, Headset, Placa de vídeo, Processador, RAM, SSD, Monitor, Teclado, Mouse, Fonte, Gabinete, Notebook, Cupom Shopee, Cupom Mercado Livre, Cupom Amazon…
  - **preço máximo e mínimo** (opcional)
- 🪟 **Aviso na tela**, por cima de tudo, com som e os botões **Abrir oferta** e **Ver no Telegram**.
- 📱 **Aviso no celular**, opcional e gratuito, pelo app ntfy.
- 🧹 **Sem avisos repetidos** (pode ligar e desligar): a mesma promoção postada em 10 grupos, com textos, emojis e links diferentes, gera **um aviso só**. Se o preço baixar, você é avisado de novo.
- 🐧 **Windows e Linux.**
- 🔒 **Privado:** tudo fica no seu PC, criptografado ([detalhes](#-privacidade-e-segurança)).

## 🚀 Como usar (5 minutos)

### 1. Baixe e abra
**Windows:** baixe o [**PromoMonitor.exe**](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/releases/latest/download/PromoMonitor.exe) e dê dois cliques. Não precisa instalar nada.

**Linux:** veja a seção [🐧 Linux](#-linux), que instala com um comando.

> **O Windows mostrou "O Windows protegeu o computador"?** Isso é normal para apps
> gratuitos sem certificado pago. Clique em **Mais informações → Executar assim mesmo**.
> O `.exe` é gerado automaticamente pelo GitHub a partir do código aberto deste repositório.

### 2. Pegue suas chaves do Telegram (só uma vez)
O app conecta na **sua** conta. Para isso o Telegram pede que cada pessoa crie as próprias chaves:

1. Entre em **<https://my.telegram.org/apps>** com seu número de telefone. O código chega no app do Telegram.
2. Preencha **App title** e **Short name** com qualquer coisa (ex: `PromoMonitor` e `promomon`). Em **Platform**, escolha *Desktop*.
3. Clique em **Create application** e copie o **api_id** (número) e o **api_hash** (texto longo).

### 3. Conecte
No Promo Monitor, abra a aba **Configurações**, cole o `api_id` e o `api_hash` e clique em **Salvar e Conectar**.
Digite seu número (ex: `+5511999999999`) e o código que o Telegram enviar.
Se você usa senha de duas etapas, ela também será pedida.

### 4. Crie seus alertas
Na aba **Alertas**, clique em **+ Novo alerta** e escolha uma **categoria pronta** ou escreva suas palavras-chave.
Use a caixa **Testar** para colar uma promoção real e conferir se o alerta dispararia.
Depois clique em **Testar aviso** para ver como o aviso aparece.

Pronto! Pode fechar a janela: o app continua rodando no ícone 🔔 perto do relógio.
Em *Configurações* dá para fazer ele **iniciar junto com o Windows**.

## 🐧 Linux
Funciona em Ubuntu 22.04 ou mais novo, Debian 12, Fedora, Mint, Pop!_OS e outras distros x86_64.
Abra o terminal e cole este comando. Ele baixa e instala só para o seu usuário, sem `sudo`:
```bash
cd /tmp && curl -fsSL https://github.com/PedroLemosSantimaria/promo-monitor-telegram/releases/latest/download/PromoMonitor-linux-x86_64.tar.gz | tar xz && ./PromoMonitor/install.sh
```
Depois abra **Promo Monitor** pelo menu de aplicativos (ou rode `promo-monitor`).

- Para desinstalar: `~/.local/lib/promo-monitor/uninstall.sh` (acrescente `--tudo` para apagar também alertas e login).
- Se preferir instalar manualmente, baixe o [pacote .tar.gz](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/releases/latest/download/PromoMonitor-linux-x86_64.tar.gz), extraia e rode `./install.sh`.
- Ao fechar a janela, o app é minimizado e continua monitorando. Isso pode ser mudado em *Configurações → Aplicativo*.

## 🔁 Promoções repetidas
Os grupos costumam repostar a mesma oferta várias vezes, e outros grupos copiam com texto diferente.
Com **Não repetir a mesma promoção** ligado (*Configurações*, ligado por padrão), o app reconhece que é a mesma oferta comparando:
- o **modelo do produto** (`A520M` ≠ `B550M`, `RTX 4060` ≠ `RTX 4070`)
- as **palavras da mensagem**, ignorando emojis, links de afiliado e termos como "oferta", "corre" e "frete grátis"
- o **preço**: se baixar mais de 3%, é considerada uma nova oferta e você é avisado

Você escolhe por quantos minutos a mesma promoção não deve repetir (padrão: 60).
As repetidas não geram aviso, mas aparecem em cinza na aba *Encontrados* marcadas como **(repetida)**, para você conferir.
Desligue a opção se quiser receber tudo.

## ⚡ Velocidade
O aviso aparece normalmente **menos de 1 segundo** depois que a promoção é postada. A aba *Encontrados* e o topo da janela mostram o atraso de cada aviso.
- O app usa criptografia nativa (`cryptg`) para decifrar as mensagens do Telegram rapidamente.
- O nome do grupo vem de um cache local, então o aviso não espera nenhuma consulta à rede.
- **Modo baixa latência** (*Configurações*, desligado por padrão) mantém sua conta "online", e o Telegram tende a entregar mensagens mais rápido para sessões online.
  O efeito colateral é que **seus contatos verão você online** o tempo todo.
- Dica: uma conexão estável (cabo em vez de Wi-Fi fraco) faz mais diferença que qualquer configuração.

## 🔎 Dicas de palavras-chave
| Você escreve | Encontra |
|---|---|
| `b550m aorus` | as duas palavras, **em qualquer ordem** |
| `"placa mae"` | a **frase exata** (acentos e maiúsculas não importam) |
| `b550` | também `B550M`, `B550-Plus` (começo de palavra) |
| `re:rtx\s?40[67]0` | expressão regular (avançado) |

- **Cada linha é uma alternativa**: basta uma combinar.
- **Ignorar se tiver**: descarta mensagens com essas palavras (ex: `suporte`, `mousepad`).
- **Preço**: em "De R$ 899 por R$ 599" o app considera **R$ 599**. Valores de cupom ("R$ 20 OFF", "acima de R$ 200") não contam como preço do produto.

## 📱 Aviso no celular (opcional)
1. Instale o app **ntfy** ([Android](https://play.google.com/store/apps/details?id=io.heckel.ntfy) / [iPhone](https://apps.apple.com/app/ntfy/id1625396347)).
2. No Promo Monitor, em *Configurações*, clique em **Gerar tópico aleatório** e depois em **Salvar configurações**.
3. No app ntfy, toque em **+** e assine esse mesmo tópico.

> Quem souber o nome do tópico consegue ler os avisos, por isso use sempre o nome aleatório.

## 🔒 Privacidade e segurança
- **Nada sai do seu PC**, exceto a conexão com o Telegram e, se você ativar, o aviso para o celular via ntfy.sh. Não há servidor próprio, telemetria nem propaganda.
- O **api_hash** e o **login do Telegram** ficam protegidos:
  - **Windows:** criptografados com o DPAPI. Só o seu usuário do Windows, naquele PC, consegue lê-los.
  - **Linux:** guardados no chaveiro do sistema (GNOME Keyring / KWallet). Sem chaveiro, vão para um arquivo que só o seu usuário pode ler (permissão 600).
- O conteúdo das mensagens **não é gravado em disco**. O histórico de encontrados fica só na memória.
- Seu número e o código de login **não são salvos**.
- O app **só lê** mensagens. Ele nunca envia nada pela sua conta.
- Para desconectar, use o botão **Sair da conta neste PC** ou, no celular, *Telegram → Configurações → Dispositivos*.
- Os dados ficam em `%APPDATA%\PromoMonitor\` (Windows) ou `~/.promo_monitor/` (Linux).

> ⚠️ **Nunca compartilhe seu `api_hash`, código de login ou a pasta `%APPDATA%\PromoMonitor`**,
> nem mesmo ao relatar um problema aqui no GitHub.

## ❓ Perguntas frequentes
<details>
<summary><b>Preciso deixar o PC ligado?</b></summary>

Sim. O app só avisa enquanto está rodando. Deixe a opção "Iniciar junto com o Windows" ligada.
</details>

<details>
<summary><b>Funciona no Mac / celular?</b></summary>

Windows e Linux têm versão pronta. No Mac dá para rodar pelo código-fonte (veja [Desenvolvimento](#️-desenvolvimento)).
No celular, use o aviso via ntfy com o computador ligado.
</details>

<details>
<summary><b>Posso ser banido do Telegram por usar isso?</b></summary>

O app usa a API oficial do Telegram e só **lê** mensagens dos grupos em que você já está, como o app do Telegram faz.
Ele não envia mensagens nem entra em grupos sozinho.
</details>

<details>
<summary><b>Recebo a mesma promoção várias vezes</b></summary>

Confira se *Não repetir a mesma promoção* está ligado em *Configurações*. Se uma repetida ainda passar,
[abra uma sugestão](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/issues/new/choose) com os dois textos da promoção: isso ajuda a melhorar a detecção.
</details>

<details>
<summary><b>O aviso não apareceu. E agora?</b></summary>

1. Clique em **Testar aviso**. Se o aviso de teste aparecer, a parte da tela está ok.
2. Use a caixa **Testar** do alerta com o texto da promoção para ver se as palavras-chave combinam.
3. Na aba **Grupos**, confira se o grupo está sendo monitorado.
4. Se ainda não funcionar, [abra um problema](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/issues/new/choose).
</details>

## 🤝 Contribuindo
Sugestões de novas categorias, melhorias na detecção de preços e correções são muito bem-vindas!
Abra uma [issue](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/issues/new/choose) ou envie um pull request.

## 🛠️ Desenvolvimento
Requer Python 3.10 ou mais novo.
```
git clone https://github.com/PedroLemosSantimaria/promo-monitor-telegram
cd promo-monitor-telegram
pip install -r requirements.txt pytest
python -m pytest tests
python run.py
```
No Windows, `iniciar.bat` cria o ambiente e abre o app, e `iniciar-debug.bat` abre com console para ver erros.

**Gerar o `.exe`**
- Windows: `build_exe.bat`, que gera `dist\PromoMonitor.exe`.
- Linux: `pip install -r requirements.txt pyinstaller && python build.py`, que gera `dist/PromoMonitor-linux-x86_64.tar.gz`.
- Release: ao publicar um Release com uma tag `vX.Y.Z`, o GitHub Actions roda os testes, gera o `.exe` e o pacote Linux, testa se os dois abrem e anexa os arquivos ao Release.

| Arquivo | Função |
|---|---|
| `promo_monitor/matcher.py` | normalização de texto, regras, extração de preço, detecção de promoções repetidas |
| `promo_monitor/categories.py` | categorias prontas (contribuições são bem-vindas!) |
| `promo_monitor/monitor.py` | conexão com o Telegram (Telethon, thread própria com asyncio) |
| `promo_monitor/popup.py` | aviso na tela |
| `promo_monitor/app.py` | interface (Tkinter) |
| `promo_monitor/secure.py` | proteção dos dados (DPAPI no Windows, chaveiro no Linux) |
| `promo_monitor/winutil.py` | instância única, iniciar com o sistema, som (Windows e Linux) |
| `linux/` | instalador e desinstalador do pacote Linux |

## 📄 Licença
[MIT](LICENSE): livre para usar, modificar e distribuir.
