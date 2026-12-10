# Segurança

## Regras inegociáveis

- **Nunca** coletar, pedir ou guardar a senha da conta Binance. Login/senha
  não fazem parte deste projeto — nem na interface, nem em arquivo.
- Conexão somente por **API key + secret**, via variáveis de ambiente ou
  cofre seguro. Segredo nunca aparece no dashboard, log ou status
  (só uma dica mascarada da chave pública).
- A chave deve ser **Spot**, com **saque (withdrawals) desativado** e
  **whitelist de IP**. O cliente consulta as restrições da chave e recusa
  operar ao vivo se saque estiver habilitado.
- **Paper é o padrão.** Testnet vem antes de qualquer live.

## Gates para ordem real

`place_market_order` só passa se TODOS forem verdadeiros:

1. `BINANCE_BOT_MODE=live`
2. `BINANCE_BOT_ALLOW_LIVE=true`
3. `BINANCE_BOT_USE_TESTNET=false`
4. Chave/secret presentes no ambiente
5. Configuração válida (limites de risco positivos etc.)
6. Chave sem permissão de saque (verificado via API)

Fora isso, levanta `LiveTradingDisabled` sem tocar no endpoint de ordens.

## Limites de risco (sempre ativos)

Teto por posição, risco por trade, perda diária máxima, drawdown máximo,
máximo de trades por dia, cooldown, stop loss, take profit e kill switch
manual no dashboard.
