# Instalar no iPhone — passo a passo honesto

Pré-requisito real: **um Mac com Xcode** (grátis na App Store) e seu
Apple ID. Não há como pular a assinatura da Apple.

## Opção A — seu iPhone, grátis (Apple ID pessoal)

1. Descompacte o zip e abra `BinanceTradingBot.xcodeproj` no Xcode.
2. Selecione o target **BinanceTradingBot** → aba **Signing &
   Capabilities** → marque **Automatically manage signing** → em
   **Team**, escolha seu Apple ID (adicione em Xcode → Settings →
   Accounts, se ainda não estiver).
3. Se o Xcode reclamar do Bundle Identifier, troque
   `com.devjosueflores.BinanceTradingBot` por um único seu, ex.:
   `com.seunome.BinanceTradingBot`.
4. Conecte o iPhone por cabo (ou Wi-Fi), selecione ele como destino
   no topo do Xcode e aperte **▶ Run**.
5. No iPhone, se pedir: Ajustes → Geral → VPN e Gerenciamento de
   Dispositivo → confie no seu certificado de desenvolvedor.
6. Pronto: o app fica na tela inicial, com a logo platina/esmeralda
   como ícone. Com Apple ID gratuito, a assinatura vale **7 dias**;
   depois é só rodar de novo pelo Xcode.

## Opção B — TestFlight / App Store (conta paga)

Com o Apple Developer Program (US$ 99/ano): Product → Archive →
Distribute App → TestFlight. Aí você instala pelo app TestFlight e
pode convidar outras pessoas. Assinatura válida por até 90 dias
por build no TestFlight.

## Gerar o arquivo .ipa (depois de assinar)

Product → Archive → Distribute App → **Ad Hoc / Development** gera o
`.ipa` assinado para os aparelhos registrados na sua conta. IPA sem
assinatura não instala em iPhone comum (sem jailbreak).

## Dentro do app (abas Início · Gráfico · Operar · Ajustes)

1. Em **Ajustes**, escolha o tema **Noite** (grafite) ou **Dia**
   (branco pérola) — fica salvo — e ajuste
   arrancada/objetivo/perda/drawdown; toque em
   **Aplicar e reiniciar paper**.
2. Em **Início**, toque em **Ligar o bot**: ele lê o gráfico real e
   compra/vende sozinho em simulação (paper) até bater a meta ou uma
   trava. **Kill switch** encerra a posição paper e para na hora.
3. Acompanhe a curva em **Gráfico** e a decisão com motivos,
   posição e stops em **Operar**.
4. API (opcional, em Ajustes): crie a chave na Binance em
   Gerenciamento de API (Spot, **saque desativado**), cole nos campos
   e salve no Keychain. “Testar conexão” só lê a conta; o secret
   nunca é exibido e o app não envia ordens reais. Nunca digite sua
   senha da Binance no app.
