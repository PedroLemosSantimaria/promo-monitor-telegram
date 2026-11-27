<div align="center">

# 🔔 Promo Monitor

**Receba um aviso na tela no segundo em que a promoção que você quer aparece nos seus grupos do Telegram.**

Placa-mãe, headset, placa de vídeo, cupom da Shopee… você escolhe o que quer e o preço máximo, e o app avisa.

[![Baixar para Windows](https://img.shields.io/badge/⬇_Baixar_para_Windows-PromoMonitor.exe-7c5cff?style=for-the-badge)](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/releases/latest/download/PromoMonitor.exe)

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
- 🧹 A mesma promoção repostada em 10 grupos gera **um aviso só**.
- 🔒 **Privado:** tudo fica no seu PC, criptografado ([detalhes](#-privacidade-e-segurança)).

## 🚀 Como usar (5 minutos)

### 1. Baixe e abra
Baixe o [**PromoMonitor.exe**](https://github.com/PedroLemosSantimaria/promo-monitor-telegram/releases/latest/download/PromoMonitor.exe) e dê dois cliques. Não precisa instalar nada.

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
- O **api_hash** e o **login do Telegram** são gravados **criptografados com o DPAPI do Windows**. Só o seu usuário do Windows, naquele PC, consegue lê-los.
- O conteúdo das mensagens **não é gravado em disco**. O histórico de encontrados fica só na memória.
- Seu número e o código de login **não são salvos**.
- O app **só lê** mensagens. Ele nunca envia nada pela sua conta.
- Para desconectar, use o botão **Sair da conta neste PC** ou, no celular, *Telegram → Configurações → Dispositivos*.
- Os dados ficam em `%APPDATA%\PromoMonitor\`.

> ⚠️ **Nunca compartilhe seu `api_hash`, código de login ou a pasta `%APPDATA%\PromoMonitor`**,
> nem mesmo ao relatar um problema aqui no GitHub.

## ❓ Perguntas frequentes
<details>
<summary><b>Preciso deixar o PC ligado?</b></summary>

Sim. O app só avisa enquanto está rodando. Deixe a opção "Iniciar junto com o Windows" ligada.
</details>

<details>
<summary><b>Funciona no Mac / Linux / celular?</b></summary>

O `.exe` é só para Windows. Em Mac e Linux dá para rodar pelo código-fonte (veja [Desenvolvimento](#️-desenvolvimento)).
No celular, use o aviso via ntfy com o PC ligado.
</details>

<details>
<summary><b>Posso ser banido do Telegram por usar isso?</b></summary>

O app usa a API oficial do Telegram e só **lê** mensagens dos grupos em que você já está, como o app do Telegram faz.
Ele não envia mensagens nem entra em grupos sozinho.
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
- Localmente: `build_exe.bat`, que gera `dist\PromoMonitor.exe`.
- Release: ao enviar uma tag `vX.Y.Z`, o GitHub Actions roda os testes, gera o `.exe` no Windows e publica na página de Releases.

| Arquivo | Função |
|---|---|
| `promo_monitor/matcher.py` | normalização de texto, regras, extração de preço, deduplicação |
| `promo_monitor/categories.py` | categorias prontas (contribuições são bem-vindas!) |
| `promo_monitor/monitor.py` | conexão com o Telegram (Telethon, thread própria com asyncio) |
| `promo_monitor/popup.py` | aviso na tela |
| `promo_monitor/app.py` | interface (Tkinter) |
| `promo_monitor/secure.py` | criptografia DPAPI |
| `promo_monitor/winutil.py` | instância única, iniciar com o Windows, som |

## 📄 Licença
[MIT](LICENSE): livre para usar, modificar e distribuir.
