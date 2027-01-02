# Testes de comportamento e limites do mock

Base: *Unit Testing: Principles, Practices, and Patterns* (Vladimir Khorikov) —
teste bom verifica **comportamento observável** e só usa dublê onde a dependência
é externa e não determinística. O resto é acoplamento ao código.

## 1. Comportamento observável vs detalhe de implementação

- **Observável**: o que o chamador vê — retorno, mudança de estado de saída
  (banco), efeito colateral no mundo externo (mensagem publicada, e-mail).
- **Implementação**: passos internos, nomes de funções privadas, ordem de
  chamadas, quantidade de queries, colaboradores internos da mesma classe.
- Regra: renomear um método privado, trocar um loop por recurso da linguagem ou
  extrair uma função **não pode** quebrar teste. Se quebrou, o teste é ruim.
- Testar implementação é teste de acoplamento: dá segurança falsa e atrapalha
  refatoração. Testar comportamento sobrevive a reescrita e ainda pega regressão.

```python
# ruim: espia chamada interna
mocker.patch.object(calc, "_arredondar")
calc.total(carrinho)
calc._arredondar.assert_called_once_with(12.345)

# bom: afirma o resultado observável
assert calc.total(carrinho) == 12.35
```

## 2. Os 4 tipos de teste do Khorikov e como escolher

| Tipo | Isola | Pega | Custo |
|---|---|---|---|
| Domínio (valor) | só lógica pura, sem colaboradores | regressão de regra | baixo, milissegundos |
| Domínio (mudança de estado) | lógica + um colaborador | regra + orquestração simples | médio |
| Colaborador (saída) | uma chamada a dependência externa | tradução/payload | baixo |
| Sobre-alocação | persiste/CONSULTA antes de agir | erro de orquestração (ex.: não checar duplicata) | alto |

- Escreva a maioria como **domínio puro**: cálculos, validações, decisões.
- Use **colaborador** só na borda (adapter de API, fila, arquivo).
- **Sobre-alocação** (substitui a dependência e depois a consulta) é raro e caro —
  só quando o processo é "consulta → decide → grava" e o erro mora na ordem.
- Teste de domínio cobre 90% da regra; não suba camada pra testar `if`.

## 3. Quando mockar — e quando NÃO mockar

**Mocke (external, não determinístico):**
- API de terceiro, gateway de pagamento, e-mail/SMS, fila, relógio, UUID,
  aleatoriedade, sistema de arquivos do hospedeiro, rede em geral.
- Não porque é "lento", mas porque **o teste não controla o resultado**.

**Não mocke:**
- **Repositório de banco**: use banco real e efêmero (container, `tmpfs`,
  SQLite em arquivo temporário). Repositório é código seu; mocká-lo testa a
  linha do meio (`action.select()`), não a query. Query quebrada, índice,
  constraint, transação e mapeamento só aparecem no banco real.
- Serviço interno, helper, colega de classe, ORM, framework.
- Mock de repositório é o sintoma clássico de teste "verde com produção
  quebrada": o mock sempre devolve o que você pediu.

## 4. Anti-padrão do teste excessivamente especioso

Sinais de over-specification:
- Mocka tudo que é injetado, mesmo sem efeito no resultado.
- Verifica argumentos exatos de chamadas internas (`assert_called_with` em
  detalhe irrelevante) — quebra quando você adiciona um campo ao payload.
- Muitas asserções sobre estrutura interna; qualquer refatoração reescreve o teste.
- Teste de getter/setter, de constante, de `__repr__`.

Tratamento: troque o mock por dependência real; asserte o **efeito final**
(linha no banco, mensagem na fila) e, no máximo, um argumento que seja contrato
real (ex.: valor cobrado, id do cliente).

## 5. Test doubles — nomes certos

| Dublê | O que faz | Onde usar |
|---|---|---|
| **Stub** | devolve resposta canned; não falha o teste | alimentar caminho (sucesso/erro/timeout) |
| **Mock** | registra chamadas e falha o teste se contrato violado | borda externa, verificar "paguei uma vez" |
| **Spy** | registra sem falhar; você afirma depois | "quantas vezes chamou" no teste |
| **Fake** | implementação funcional simplificada | banco em memória, fila local — prefira a mock |

- Prefira **stub** para entrada e **fake** para infraestrutura; **mock** só no
  contrato de borda. Spy é para registro, não para prender ordem interna.
- `unittest.mock` faz os quatro: `Mock(return_value=...)` = stub;
  `assert_called_once_with` = mock/spy. Escolher o uso é responsabilidade sua.

## 6. Testes de integração e regra de balanceamento

- **Integração** = exercita o sistema real até a borda controlada: banco real,
  ORM real, HTTP em processo; dublê só no que sair da máquina.
- Estratégia padrão: **pirâmide invertida do domínio** — muitos testes de
  domínio (rápidos) + poucos de integração por fluxo crítico (lento, abre
  banco) + contrato de borda. Não é "tudo unitário".
- Fluxo que grava + lê de banco merece teste de integração; o mock do repo só
  serve se a query já tem teste próprio no banco real.
- Ferramenta: banco temporário por sessão + transação por teste (rollback) ou
  container efêmero (`testcontainers`, `pytest-postgresql`). Nunca banco de dev.

## 7. Sinais de teste ruim

1. Quebra quando você renomeia algo privado ou move método.
2. Precisa de 5 mocks para exercitar 1 regra.
3. Passa, mas a produção quebra no mesmo caminho.
4. Asserta `assert_called_with` de detalhe que não é contrato.
5. Teste lê o banco só para descobrir se o mock foi chamado.
6. Nome descreve implementação ("chama repo.save") em vez de regra
   ("rejeita pedido duplicado").
7. Teste que testa o próprio mock.

## 8. Checklist curto

- [ ] O nome do teste descreve regra/efeito, não método chamado?
- [ ] Asserção final é sobre retorno, estado persistido ou borda externa?
- [ ] Algum mock está escondendo repositório de banco ou serviço interno?
- [ ] Dependência externa/não determinística está isolada (stub/fake)?
- [ ] Renomear privado, extrair função ou reordenar passos mantém o teste verde?
- [ ] Fluxo crítico grava e lê no banco real (integração)?
- [ ] Mock só afirma contrato (valor, id, "uma vez"), não estrutura interna?
