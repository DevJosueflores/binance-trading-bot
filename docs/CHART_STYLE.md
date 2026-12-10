# Estilo do gráfico — o mesmo em todo lugar

O gráfico da apresentação (loop da tela de terminal no README) é o padrão
visual do projeto. Android, iOS e a tela de computador pelo terminal seguem
a mesma ordem, para quem vê a apresentação reconhecer o gráfico ao abrir
qualquer versão:

- **Linha principal esmeralda** (vermelha só quando o PnL da sessão está
  negativo), espessura ~2,5–3, junções arredondadas e curva suavizada
  subindo e descendo com os dados reais — nunca movimento inventado.
- **Área sob a linha** em degradê menta/esmeralda transparente.
- **Grade leve** horizontal e vertical atrás da curva.
- **Ponto ao vivo na ponta** da linha, com borda branca e anel pulsante,
  acompanhando o último valor.
- **Preço em platina tracejado** como série secundária onde as duas séries
  aparecem juntas (Android e terminal).
- Temas **Noite/Dia** mantêm as mesmas cores de série; só fundo, grade e
  texto acompanham o tema.

Implementações: `ChartView` no Android, Swift Charts no iOS e canvas na
tela desktop do core Python. Mudança de estilo de gráfico precisa ser
aplicada nas três versões e no loop de apresentação ao mesmo tempo.
