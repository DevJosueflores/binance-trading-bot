# Contribuindo

Obrigado pelo interesse no Binance Trading Bot.

## Princípios

- **Paper primeiro**: nenhuma contribuição pode enviar ordem real por padrão.
- **Real, não simulado disfarçado**: dado sintético sempre identificado.
- **Sem promessa de lucro** em código, docs ou UI.
- **Segredos nunca** no código, em issue ou em PR. API key só Spot, sem saque.

## Como contribuir

1. Abra uma issue descrevendo o problema/ideia antes de mudanças grandes.
2. Faça fork, crie uma branch e mantenha o escopo focado.
3. Rode os testes do core: `cd core && python3 -m unittest discover -s tests -v`
4. Android: `./android/build.sh` precisa gerar o APK. iOS: compile no Xcode.
5. Abra o PR explicando o que mudou e como você testou.

## Áreas abertas

- Novos indicadores explicáveis e testes da estratégia
- Acessibilidade e localização dos apps
- Documentação e exemplos de uso da CLI
