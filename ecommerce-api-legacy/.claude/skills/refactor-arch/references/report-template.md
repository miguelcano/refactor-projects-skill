# Template do Relatório de Auditoria (Fase 2)

O relatório é impresso no terminal ao fim da Fase 2 e, após a confirmação, salvo como Markdown (Fase 3.0). Use **exatamente** a estrutura abaixo. O texto das descrições pode ser em português; os rótulos (`File:`, `Description:` etc.) ficam como no template.

## Regras

1. Ordem: todos os CRITICAL, depois HIGH, MEDIUM, LOW. Dentro do mesmo nível, ordene por impacto.
2. IDs sequenciais `F-01`, `F-02`, ... seguindo essa ordem.
3. `File:` sempre com caminho relativo à raiz do projeto e linhas exatas: `arquivo:12`, `arquivo:12-40` ou `arquivo:12, 28, 55`. Vários arquivos com o mesmo anti-pattern → **um único finding** com uma linha `File:` por arquivo.
4. `Evidence:` traz o trecho real (até 3 linhas) que comprova o problema. Se o trecho contiver crases (template literals JS), use um code span com crases duplas: ``` `` console.log(`x ${y}`) `` ``` — nunca escape com `\`.
5. `Summary` deve bater com a contagem de findings; `Total` = soma.
6. Inclua a seção "Deprecated APIs" mesmo que vazia (escreva `None detected` e a justificativa).
7. Nada de findings genéricos ("código ruim"): cada um é acionável e mapeado a um padrão do playbook.

## Estrutura

````markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do diretório>
Stack:   <Linguagem> + <Framework versão> (<banco/ORM>)
Files:   <N> analyzed | ~<L> lines of code
Profile: <Monolito desestruturado | Camadas parciais | MVC adequado>
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### F-01 [CRITICAL] <Nome do anti-pattern> (AP-xx)
File: <caminho>:<linhas>
Evidence: `<trecho de código>`
Description: <o que acontece, concretamente, neste código>
Impact: <consequência para segurança / manutenção / desempenho>
Recommendation: <correção proposta> (PB-xx)

### F-02 [HIGH] ...

## Deprecated APIs
| API | Location | Modern replacement |
|-----|----------|--------------------|
| `datetime.utcnow()` | models/task.py:15 | `datetime.now(timezone.utc)` |

## Architecture Overview
- Current: <como as responsabilidades estão distribuídas hoje>
- Target:  <estrutura MVC proposta, em uma ou duas linhas>

================================
Total: <N> findings
================================
````

Logo após o relatório (somente no terminal, não no arquivo salvo), a última linha da resposta deve ser:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

## Exemplo de finding bem escrito

```markdown
### F-02 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129
Evidence: `cursor.execute("SELECT * FROM produtos WHERE id = " + str(id))`
Description: Todas as queries são montadas por concatenação de strings com dados vindos da requisição; o login concatena email e senha.
Impact: Um payload como `' OR '1'='1` no login autentica sem senha; é possível ler ou apagar qualquer tabela.
Recommendation: Usar queries parametrizadas (`?`) em todos os acessos (PB-02).
```
