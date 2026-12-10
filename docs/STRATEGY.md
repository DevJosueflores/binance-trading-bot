# Estratégia — leitura de gráfico nível sênior

Raciocínio por **confluência explicável** (`src/binance_bot/analysis.py` +
`strategy.py`), como um trader experiente lê o gráfico. É regra
transparente e auditável — não promessa de lucro nem "experiência humana".

## O que ele lê antes de decidir

- **Estrutura de mercado**: swings HH/HL (alta) vs LH/LL (baixa) e
  break of structure (fechamento além do último swing).
- **Suporte/resistência**: clusters de swings com nº de toques; entrada
  perto de resistência é penalizada (localização ruim), perto de suporte
  com defesa é favorecida.
- **Tendência**: EMA 9/21/50 alinhadas, ponderadas pela força do **ADX**.
- **Momentum**: RSI (zona saudável, sobrecompra, recuperação de pullback),
  histograma MACD, ROC e divergência de RSI em topo.
- **Volume e candle**: volume relativo, engolfo de alta, pavio de rejeição
  em suporte/resistência.
- **Volatilidade/regime**: ATR vs mediana histórica; regime
  uptrend/downtrend/range/volatile — volatilidade extrema = fica de fora.
- **Multi-timeframe**: timeframe maior (x5, por reamostragem) como filtro
  de contexto; não entra contra HTF fortemente baixista.

## Timing de entrada e saída

- Score de confluência **-100..+100** com componentes separados
  (structure/trend/momentum/location/volume/candle/volatility).
- Entrada só com score >= 30, **reward:risk >= 1.5** até a resistência,
  sem perseguir preço estendido acima da EMA21 (espera pullback) e fora
  de regime de baixa/volátil. Se não entra, `waiting_for` diz exatamente
  o que falta.
- Plano por estrutura: stop de invalidação abaixo do suporte/ATR, alvo na
  resistência (ou projeção 2R), R:R calculado antes de entrar.
- Saída: colapso de confluência, estrutura virando LH/LL, RSI >= 80 ou
  rejeição em resistência — além de stop/take do gerenciador de risco.
- Tamanho da posição usa a distância real do stop do plano, mantendo o
  teto de risco por trade e todos os limites (perda diária, drawdown,
  cooldown, kill switch). **Paper é o padrão; nenhuma ordem real.**

## Limites honestos

- Regras de confluência, não aprendizado de máquina nem garantia.
- Backtest sintético valida o motor, não prevê retorno.
- Sem websocket: REST público por tick (300 candles), fallback sintético
  identificado quando offline.
