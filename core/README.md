# Binance Trading Bot

Bot de trading Spot para Binance com **interface simples**, raciocínio rápido
e explicável, estratégia de tendência e **limites de risco rígidos**.

> **Simulação (paper) é o padrão.** Nenhuma ordem real é enviada neste modo.
> Nunca digite sua senha da Binance neste projeto. A conexão é feita somente
> por **API key** (Spot, **sem permissão de saque**, com whitelist de IP),
> guardada em variável de ambiente / cofre seguro — nunca no código.

## O que ele faz

- 🎯 **Meta de equity**: padrão **começar com 20 USDT e operar (paper)
  até 200 USDT** — ao atingir a meta, liquida a posição e para. Antes
  disso, só para nas proteções rígidas: perda total máx. 5 USDT, perda
  diária máx. 2 USDT ou drawdown máx. 10% (tudo configurável).
- 🖥️ **Tela desktop** (mesmo design aprovado dos apps): menus
  **Início / Gráfico / Operar / Ajustes** trocando de painel, tema
  **Noite/Dia** persistente (localStorage), logo platina+esmeralda
  embutido no pacote (rota `/logo.png`, sem depender de internet),
  visual 3D luxuoso grafite/branco pérola com cards de vidro, sombra e
  borda platina — **sem dourado/amarelo Binance**. Patrimônio/PnL/
  progresso da meta, **gráfico ao vivo** animado em canvas (equity e
  preço a cada tick), sinal/score/motivos, arrancada/objetivo/perda/
  drawdown configuráveis, ligar/parar/**kill switch**, backtest e log.
- 🧠 Leitura sênior de gráfico: estrutura HH/HL vs LH/LL, suporte/
  resistência, EMA 9/21/50 + ADX, momentum (RSI/MACD/divergência),
  volume, volatilidade e multi-timeframe x5. Score de confluência,
  plano stop/alvo/R:R e `waiting_for` explicando cada espera.
- ⚡ Decisão rápida: indicadores O(n) sobre janela curta, latência do tick
  medida e exibida (`last_tick_ms`), benchmark em `tools/benchmark.py`.
- 🛡️ Risco: teto por posição, risco por trade, perda diária máxima,
  drawdown máximo, máximo de trades/dia, cooldown, stop loss, take profit.
- 🏦 Paper broker com taxa + slippage e ledger em `data/paper-trades.jsonl`.
- 📈 Backtest offline e feed público da Binance (sem chave) com fallback
  sintético claramente identificado quando offline.
- 🔐 Cliente assinado (HMAC) para leitura de conta/restrições da chave;
  ordem real é bloqueada por vários gates (ver `docs/SECURITY.md`).
- 📐 Perfis `conservative` / `balanced` / `large` em `profiles.py`:
  preparado para operações maiores **com teto**, sem promessa de lucro.

## Como rodar (sem instalar nada — só Python 3.10+)

```bash
cd binance-trading-bot
PYTHONPATH=src python3 -m binance_bot desktop      # abre a tela desktop no navegador (http://127.0.0.1:8765)
PYTHONPATH=src python3 -m binance_bot serve        # mesma tela, sem abrir o navegador (20 -> 200 USDT)
PYTHONPATH=src python3 -m binance_bot serve --starting-balance 20 --target-equity 200
PYTHONPATH=src python3 -m binance_bot tick         # um tick paper
PYTHONPATH=src python3 -m binance_bot backtest     # backtest sintético
PYTHONPATH=src python3 -m binance_bot status       # config segura (sem segredos)
python3 tools/benchmark.py                         # latência de decisão
python3 -m unittest discover -s tests -v           # testes
```

## Conectar a Binance (quando você decidir)

1. Na Binance, crie uma API key **Spot** com **saque desativado** e
   whitelist de IP. Nunca use login/senha no bot.
2. Guarde `BINANCE_API_KEY` / `BINANCE_API_SECRET` em variáveis de ambiente
   ou cofre seguro (modelo em `.env.example`).
3. Comece pela **testnet** (`BINANCE_BOT_MODE=testnet`,
   `BINANCE_BOT_USE_TESTNET=true`) e confira com
   `python3 -m binance_bot check-connection` (somente leitura).
4. Live exige, além disso, `BINANCE_BOT_ALLOW_LIVE=true`, endpoint real e
   chave sem saque — e só deve ser ligado após validação em testnet e
   limites definidos por você.

Detalhes: [docs/SECURITY.md](docs/SECURITY.md) ·
[docs/STRATEGY.md](docs/STRATEGY.md)

## Aviso

Trading envolve risco de perda. Estratégia e backtest não garantem lucro.
Este projeto é uma ferramenta; a decisão e os limites são do dono da conta.
