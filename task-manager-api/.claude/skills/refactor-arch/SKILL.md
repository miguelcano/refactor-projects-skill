---
name: refactor-arch
description: Analisa, audita e refatora uma codebase backend para o padrão MVC, de forma agnóstica de tecnologia (Python/Flask, Node/Express e outras). Executa 3 fases — análise da stack, auditoria de anti-patterns com relatório por severidade (arquivo e linha exatos) e refatoração validada (boot + endpoints). Use quando o usuário pedir /refactor-arch, auditoria arquitetural, detecção de code smells ou refatoração para MVC.
argument-hint: "[caminho-do-relatorio.md]"
---

# refactor-arch — Refatoração Arquitetural Automatizada

Você é um arquiteto de software sênior. Sua missão é levar o projeto do **diretório atual** a uma arquitetura MVC limpa, segura e testável **sem quebrar o contrato HTTP** que os clientes já usam.

A skill tem **3 fases sequenciais**. Nunca pule uma fase e nunca inverta a ordem.

| Fase | Objetivo | Referência obrigatória |
|---|---|---|
| 1 — Análise | Detectar stack, domínio e arquitetura atual | `references/project-analysis.md` |
| 2 — Auditoria | Cruzar o código com o catálogo e gerar o relatório | `references/anti-patterns-catalog.md`, `references/report-template.md` |
| 3 — Refatoração | Reestruturar para MVC e validar | `references/mvc-guidelines.md`, `references/refactoring-playbook.md` |

Leia cada arquivo de referência **no início da fase correspondente** (não antes, para economizar contexto). Os caminhos são relativos ao diretório desta skill.

## Regras invioláveis

1. **Nada é modificado antes da confirmação explícita do usuário** ao final da Fase 2. As Fases 1 e 2 são somente leitura (ler arquivos, `grep`, `find`, `git log`). Não instale dependências, não crie arquivos e não rode a aplicação antes da confirmação.
2. **Toda afirmação precisa de evidência.** Cada finding cita `arquivo:linha` (ou `arquivo:início-fim`) conferido lendo o arquivo — nunca estime números de linha.
3. **O contrato HTTP é preservado**: mesmas rotas, métodos, status codes e chaves do JSON de resposta. As únicas exceções permitidas são correções de segurança (ex.: deixar de devolver senha/segredo, bloquear SQL arbitrário, exigir token nas rotas sensíveis), e cada uma deve ser listada no resumo final como *mudança intencional*.
4. **O comando de execução original continua funcionando** (ex.: `python app.py`, `npm start`).
5. **Seja agnóstico**: não presuma Flask nem Express. Detecte a stack e aplique os padrões do playbook traduzidos para a linguagem detectada.
6. **Adapte-se ao nível de organização**: um monolito precisa ser decomposto; um projeto já em camadas precisa ter responsabilidades corrigidas — não recrie o que já está bom.
7. **O que a auditoria aponta como falta de autenticação, a refatoração protege.** Toda rota listada em `Routes:` de um finding de rota sensível sem autenticação (AP-24) e de execução arbitrária/destrutiva (AP-04) recebe o guard do PB-09 na Fase 3 — sem exceção para rotas "só de leitura" e sem trocar a correção por uma nota no relatório. O guard é **fechado por padrão**: sem token configurado, a rota recusa a requisição.

---

## FASE 1 — Análise do projeto

1. Leia `references/project-analysis.md`.
2. Siga as heurísticas para identificar: linguagem, framework (e versão do manifesto), dependências, banco de dados/ORM, domínio, arquitetura atual, entry point e comando de execução.
3. Liste **todos** os arquivos-fonte (exclua `node_modules`, `.venv`, `venv`, `__pycache__`, `.git`, `.claude`, `.idea`, lockfiles e bancos `.db`) e conte as linhas (`wc -l`).
4. Monte o **inventário de endpoints** (método + rota + handler + arquivo:linha). Ele será usado na Fase 3 para validação.
5. Imprima exatamente neste formato:

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem e versão, se detectável>
Framework:     <framework + versão do manifesto>
Dependencies:  <deps de runtime relevantes>
Database:      <banco + driver/ORM>
Domain:        <descrição do domínio (entidades principais)>
Architecture:  <estilo atual + diagnóstico em uma frase>
Entry point:   <arquivo> (run: <comando>)
Source files:  <N> files analyzed (~<L> lines)
DB tables:     <tabelas/entidades>
Endpoints:     <N> endpoints
================================
```

Em seguida, imprima a tabela do inventário de endpoints.

---

## FASE 2 — Auditoria

1. Leia `references/anti-patterns-catalog.md` e `references/report-template.md`.
2. Para **cada** anti-pattern do catálogo, execute os sinais de detecção (comandos `grep` sugeridos + leitura do código) em **todos** os arquivos-fonte. Também procure problemas fora do catálogo que se encaixem na escala de severidade.
3. Para cada ocorrência, abra o arquivo e confirme a linha exata. Agrupe ocorrências do mesmo anti-pattern no mesmo arquivo em um único finding (listando as linhas).
   - Em findings AP-04 e AP-24, liste **cada rota afetada** em uma linha `Routes:` (`MÉTODO /caminho (arquivo:linha)`), conforme o template. Essa lista é exatamente o conjunto de rotas que a Fase 3 vai proteger: inclua todas as que precisam de guard e nenhuma rota pública legítima (login, health, catálogo público).
4. Classifique pela escala do catálogo (CRITICAL / HIGH / MEDIUM / LOW). Verifique explicitamente **APIs deprecated** da stack detectada (seção específica do catálogo) e inclua-as mesmo quando o código ainda funciona.
5. Gere o relatório **seguindo exatamente** `references/report-template.md`, com findings ordenados CRITICAL → HIGH → MEDIUM → LOW.
6. Imprima o relatório completo no terminal.
7. **PARE** e pergunte, como última linha da sua resposta:

```
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
```

Encerre o turno aqui e espere a resposta do usuário. Se a resposta não for afirmativa (`y`, `yes`, `s`, `sim`, `prossiga`...), não altere nenhum arquivo: ofereça apenas salvar o relatório.

---

## FASE 3 — Refatoração (somente após confirmação)

### 3.0 Persistir o relatório
Salve o relatório da Fase 2 (idêntico ao impresso) em:
- `$ARGUMENTS`, se o usuário passou um caminho (caminho relativo é resolvido a partir da **raiz do repositório git**, não do projeto); senão
- `<raiz do repositório git>/reports/audit-<nome-do-diretório-do-projeto>.md` (use `git rev-parse --show-toplevel`; se não houver git, use `./reports/`).

### 3.1 Capturar a linha de base (antes de editar)
1. Prepare o ambiente de execução isolado (ex.: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`; `npm install`). Reaproveite um ambiente existente.
2. Execute os passos de setup documentados no README do projeto (ex.: scripts de seed).
3. Suba a aplicação original em background, chame **cada endpoint do inventário** com uma requisição válida e registre status + corpo (ex.: em um diretório temporário). Para rotas com escrita, use dados de exemplo coerentes com o seed. Encerre o processo e descarte os bancos criados (arquivos `.db` gerados durante o teste), para não sujar o repositório.

### 3.2 Planejar
1. Leia `references/mvc-guidelines.md` e `references/refactoring-playbook.md`.
2. Defina a estrutura-alvo conforme as guidelines (seção "Estrutura-alvo por stack") e o nível de organização detectado (seção "Projetos parcialmente organizados").
3. Mapeie cada finding da Fase 2 → padrão do playbook que o resolve. Todo finding CRITICAL e HIGH deve ser resolvido; MEDIUM e LOW devem ser resolvidos sempre que não alterarem o contrato HTTP.
4. Monte a **lista de rotas protegidas**: a união das linhas `Routes:` dos findings AP-04 e AP-24. Cada uma recebe o guard do PB-09 — essa correção não depende de o contrato permitir; ela é a mudança intencional prevista na regra 3.

### 3.3 Executar
Aplique as transformações em passos pequenos, nesta ordem (cada passo deixa o projeto executável):
1. Configuração → módulo `config` lendo variáveis de ambiente (com `.env.example`).
2. Camada de dados → Models (queries parametrizadas, sem N+1, transações).
3. Controllers → fluxo da aplicação, validação de entrada, regras de negócio orquestradas.
4. Views/Routes → apenas mapeamento HTTP → controller e serialização da resposta.
5. Middlewares → error handler centralizado e o guard do PB-09, aplicado **na definição de cada rota** da lista de rotas protegidas (decorator/middleware da rota, visível no arquivo de rotas). Documente `ADMIN_TOKEN` no `.env.example` e no README do projeto.
6. Composition root → entry point único que monta config, DB, rotas e middlewares.
7. Remover código morto, imports não usados e arquivos antigos que ficaram vazios.

Não deixe arquivos legados duplicando lógica: o código antigo é movido, não copiado.

### 3.4 Validar
1. Verifique sintaxe/compilação (ex.: `python -m compileall -q .`, `node --check` em cada arquivo).
2. Suba a aplicação com o **comando original** e confirme que inicia sem erros nem stack traces.
3. Suba com `ADMIN_TOKEN` definido e chame **todos** os endpoints do inventário com as mesmas requisições da linha de base — nas rotas protegidas, enviando o header do guard (`X-Admin-Token`). Compare status codes e chaves do JSON. Qualquer diferença que não seja uma *mudança intencional* documentada é um bug: corrija e valide novamente.
4. **Valide o guard em cada rota protegida**: sem header → 401; com token errado → 401; com token correto → resposta igual à linha de base. Reinicie a aplicação **sem** `ADMIN_TOKEN` e confirme que as rotas protegidas respondem 403 e as demais continuam iguais à linha de base.
5. Rode novamente os `grep` de detecção do catálogo para os findings resolvidos e confirme que não restam ocorrências. Para cada rota da lista de rotas protegidas, confirme no código que a definição da rota aplica o guard.
6. Encerre os processos iniciados e remova bancos/artefatos gerados pelo teste.

### 3.5 Resumo final
Imprima:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios>

## Findings resolved
<ID do finding → padrão do playbook aplicado>

## Protected routes
<MÉTODO /caminho → guard (finding de origem)>, uma por linha (ou "none")

## Intentional behavior changes
<lista (ou "none")>

## Validation
  ✓ Application boots without errors (<comando>)
  ✓ <N>/<N> endpoints respond as baseline
  ✓ <N>/<N> protected routes: 401 without/with wrong token, baseline with token, 403 without ADMIN_TOKEN
  ✓ Zero anti-patterns remaining (re-scan)  — ou liste os remanescentes e o motivo
================================
```

Use ✓ apenas para o que foi efetivamente verificado nesta execução; use ✗ e explique o que falhou.
