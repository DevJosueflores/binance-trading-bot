<div align="center">

<img src="docs/assets/logo.png" width="180" alt="Binance Trading Bot logo">

# Binance Trading Bot

**Android · iOS · Terminal/CLI · Python core — paper trading com leitura de gráfico explicável**

[![CI](https://github.com/DevJosueflores/binance-trading-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/DevJosueflores/binance-trading-bot/actions/workflows/ci.yml)
![Paper first](https://img.shields.io/badge/modo-paper%20(simula%C3%A7%C3%A3o)-10b981)
![Sem ordem real](https://img.shields.io/badge/ordem%20real-bloqueada-334155)

<img src="docs/assets/architecture-loop.gif" width="860" alt="Loop animado: telas do app, gráfico ao vivo e fluxo do bot">

</div>

> **Paper (simulação) é o padrão em todas as versões.** Nenhuma ordem real é
> enviada. Nunca digite sua senha da Binance neste projeto: a conexão opcional
> é só por **API key Spot sem permissão de saque**, e o teste de conexão é
> somente leitura. Não há promessa de lucro — trading envolve risco de perda.

## O aplicativo

Mesma estrutura nativa no Android e no iOS, com menus **Início · Gráfico ·
Operar · Ajustes**, tema **Noite/Dia** persistente e identidade platina +
esmeralda em visual 3D luxuoso (grafite no escuro, branco pérola no claro).

<img src="docs/assets/screens-dark.png" width="860" alt="Telas do app no tema Noite: Início, Gráfico, Operar e Ajustes">

<img src="docs/assets/screens-light.png" width="860" alt="Telas do app no tema Dia: Início, Gráfico, Operar e Ajustes">

### Tela de computador pelo terminal

Quem preferir usar pelo terminal abre a tela desktop com o mesmo design
(menus, temas Noite/Dia, logo e gráfico ao vivo) com um comando — ver
[Terminal / CLI](#terminal--cli). Imagem de apresentação do conceito;
os valores são ilustrativos e o modo real do projeto é paper.

<img src="docs/assets/desktop-terminal.png" width="860" alt="Apresentação da tela de computador do bot aberta pelo terminal">

- **Início** — patrimônio, PnL, progresso da meta, ligar/parar e kill switch.
- **Gráfico** — gráfico ao vivo de patrimônio/preço e resumo da sessão.
- **Operar** — o bot controla compra e venda **em paper**: sinal, score e
  motivos explicáveis (EMA 9/21/50, RSI, suporte/resistência), posição,
  stops e histórico. Sem alavancagem e sem ordem manual.
- **Ajustes** — tema Noite/Dia, arrancada/objetivo/perda/drawdown
  configuráveis e API somente leitura (segredo no Keychain/Keystore, nunca
  exibido).

### Arrancada → objetivo

Você informa o **valor de arrancada** e o **valor objetivo** (ex.: 20 → 200
USDT, só um exemplo). O bot opera em paper a partir da arrancada e para ao
atingir o objetivo — ou antes, se uma trava rígida disparar: perda total
máxima, perda diária máxima ou drawdown máximo. Tudo configurável.

## Estrutura do repositório

```text
android/   App Android nativo (Java, sem WebView) + build.sh do APK
ios/       App iOS nativo (SwiftUI) + projeto Xcode
core/      Motor Python: estratégia, risco, paper broker, dashboard e CLI
docs/      Segurança, estratégia e imagens/loop de apresentação
```

## Terminal / CLI

O core Python roda direto no terminal, sem instalar dependências
(Python 3.10+):

```bash
cd core
PYTHONPATH=src python3 -m binance_bot desktop      # abre a tela desktop no navegador
PYTHONPATH=src python3 -m binance_bot status       # config segura, sem segredos
PYTHONPATH=src python3 -m binance_bot tick         # um tick paper (dados públicos)
PYTHONPATH=src python3 -m binance_bot backtest     # backtest sintético offline
PYTHONPATH=src python3 -m binance_bot serve        # dashboard http://127.0.0.1:8765
PYTHONPATH=src python3 -m binance_bot serve --starting-balance 20 --target-equity 200
PYTHONPATH=src python3 -m binance_bot check-connection   # teste read-only da API key
python3 -m unittest discover -s tests -v           # testes do core
```

O comando `desktop` abre a **tela de computador** do bot no navegador
(http://127.0.0.1:8765) com o mesmo design dos apps: menus
Início/Gráfico/Operar/Ajustes, tema Noite/Dia, logo e gráfico ao vivo —
tudo em paper, sem ordem real. `serve` sobe a mesma tela sem abrir o
navegador automaticamente.

Instalando o pacote (`pip install .` dentro de `core/`), o mesmo acesso vira
o comando `binance-bot <desktop|status|tick|backtest|serve|check-connection>`.

Chaves, se você quiser testar a conexão, só por variável de ambiente e com
saque **desabilitado** na Binance (Gerenciamento de API):

```bash
export BINANCE_API_KEY="..."      # Spot, sem saque, whitelist de IP
export BINANCE_API_SECRET="..."   # nunca commite, nunca cole em chat
```

## Android

```bash
cd android
./build.sh    # gera o APK (aapt2 -> javac -> d8 -> zipalign -> apksigner)
```

Instale o APK gerado no celular Android (permita instalar de fonte
desconhecida se o sistema pedir). Requer Android SDK local para compilar.

## iOS

Abra `ios/BinanceTradingBot.xcodeproj` no Xcode (Mac), selecione seu Apple ID
em *Signing & Capabilities* e rode no iPhone. Por regra da Apple, não existe
instalação direta sem assinatura: conta gratuita vale 7 dias; TestFlight/App
Store exigem o Apple Developer Program. Detalhes em `ios/INSTALL_IPHONE.md`.

## Como o bot decide

Leitura de gráfico explicável, sem caixa-preta: estrutura de mercado,
suporte/resistência, EMA 9/21/50, RSI e score de confluência. Cada decisão
mostra os motivos; se não é hora de entrar, ele diz o que está esperando.
Gestão de risco sempre ativa: teto por posição, stop loss, take profit,
cooldown, perda diária/total, drawdown e kill switch. Detalhes em
[`docs/STRATEGY.md`](docs/STRATEGY.md) e [`docs/SECURITY.md`](docs/SECURITY.md).

## Segurança e risco — leia

- Paper por padrão; ordem real bloqueada por gates no core e inexistente
  nos apps (só leitura de conta no teste de conexão).
- Nunca use senha da Binance. API key somente Spot, **sem saque**, com
  whitelist de IP. Segredos ficam no Keychain (iOS), Keystore (Android) ou
  variável de ambiente (CLI) — nunca no código nem no repositório.
- Backtest e simulação não preveem resultado futuro. Cripto é volátil;
  você pode perder dinheiro operando de verdade em qualquer plataforma.

## Contribuir

Issues e PRs são bem-vindos — veja [`CONTRIBUTING.md`](CONTRIBUTING.md).
Mantenha o princípio do projeto: **real, não simulado disfarçado**; paper
primeiro; nada de promessa de lucro.

---

## English summary

Native **Android** (Java) and **iOS** (SwiftUI) apps plus a dependency-free
**Python core/CLI** for paper trading on Binance Spot public data. Same
structure everywhere: Home · Chart · Trade · Settings, persistent Night/Day
theme, configurable starting balance and target equity, live chart,
explainable signal (EMA/RSI/support-resistance/confluence score), hard risk
stops and kill switch. **Paper by default — no real orders are sent**; the
optional API-key check is read-only (Spot key, withdrawals disabled). Run the
CLI with `PYTHONPATH=src python3 -m binance_bot <status|tick|backtest|serve>`
inside `core/`. iOS installation requires Apple signing (Xcode/TestFlight).

## Licença

[MIT](LICENSE)
