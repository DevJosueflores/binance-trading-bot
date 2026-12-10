# Contribuindo

Obrigado pelo interesse no Binance Trading Bot. As portas estão abertas:
você não precisa de autorização prévia para fazer fork, pegar uma issue
`help wanted` e abrir um PR.

## Princípios

- **Exclusivo para Binance Spot**: dados, pares e API são da Binance.
  Contribuições para outra exchange estão fora do escopo.
- **Paper primeiro**: nenhuma contribuição pode enviar ordem real por padrão.
- **Real, não simulado disfarçado**: dado sintético sempre identificado.
- **Sem promessa de lucro** em código, docs ou UI.
- **Segredos nunca** no código, em issue ou em PR. API key só Spot, sem
  saque, com whitelist de IP. Nunca peça nem envie senha da Binance.
- **Identidade visual**: logo platina + esmeralda e temas Noite/Dia são a
  identidade aprovada; mudanças visuais grandes precisam de aprovação antes.

## Como contribuir

1. Escolha uma issue aberta com `help wanted` (ou abra uma issue/Discussion
   com a sua ideia antes de mudanças grandes) e comente que vai pegar.
2. Faça fork, crie uma branch e mantenha o escopo focado.
3. Rode os testes do core: `cd core && python3 -m unittest discover -s tests -v`
4. Android: `./android/build.sh` precisa gerar o APK. iOS: compile no Xcode.
5. Abra o PR explicando o que mudou, por que soma ao projeto e como testou.

## Revisão e merge

Todo PR passa por avaliação de mérito (se soma ao projeto e é saudável),
revisão de código e testes rigorosos. O merge só acontece com a aprovação
final do mantenedor. Isso protege o projeto e também quem contribui:
nada entra sem estar revisado e funcionando.

## Áreas abertas

- Estratégia: novos indicadores explicáveis e testes no core Python
- Backtest com dados históricos reais da Binance
- Apps Android/iOS: gráfico, alertas, acessibilidade e localização
- Terminal/desktop e CLI: testes, exemplos e usabilidade
- Segurança: API key somente leitura e gates anti-ordem-real
- Documentação, guia de primeiros passos e tradução
- Testes automatizados mobile e CI

Veja as oportunidades atuais nas issues `help wanted` do repositório.
