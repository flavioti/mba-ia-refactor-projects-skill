================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   34 analyzed | ~1210 lines of code
Date:    2026-11-26

## Summary
CRITICAL: 2 | HIGH: 2 | MEDIUM: 2 | LOW: 1

| # | Severity | Anti-pattern | Location |
|---|---|---|---|
| F-01 | CRITICAL | Credenciais de teste em texto puro no seed (AP-03) | `seed.py:12-14` |
| F-02 | CRITICAL | Escrita e exclusão de tasks e categorias sem autenticação (AP-04) | `routes/task_routes.py:18-31`, `routes/category_routes.py:13-26` +3 |
| F-03 | HIGH | Leitura de dados pessoais e de tarefas sem autenticação (AP-04) | `routes/user_routes.py:9-16`, `routes/user_routes.py:37-39` +5 |
| F-04 | HIGH | Acoplamento forte: SMTP instanciado no método de negócio e seed dependente do app global (AP-08) | `services/notification_service.py:25`, `seed.py:4` |
| F-05 | MEDIUM | Validação de tipo ausente em campos de texto, resultando em 500 (AP-12) | `validators/task_validator.py:31-32`, `validators/category_validator.py:13`, `validators/category_validator.py:26-27` |
| F-06 | MEDIUM | Lógica de contagem e atraso duplicada entre Python e SQL (AP-16) | `services/report_service.py:63`, `services/report_service.py:70-72`, `services/report_service.py:100-101` +2 |
| F-07 | LOW | Código morto: módulo de notificação e configuração SMTP não usados (AP-20) | `services/notification_service.py:1-52`, `config/settings.py:32-35` |

## Findings

### F-01 [CRITICAL] Credenciais de teste em texto puro no seed
Catalog: AP-03
File:
- seed.py:12-14
Evidence:
```python
("João Silva", "joao@email.com", "12**", "admin"),
("Maria Santos", "maria@email.com", "ab**", "user"),
("Pedro Oliveira", "pedro@email.com", "pa**", "manager"),
```
Description: As senhas do seed ficam em texto puro no código. O hash é gerado (`set_password`, seed.py:34), mas a senha do admin é conhecida por quem lê o repositório. Verificado: `POST /login` com `joao@email.com` e a senha do seed retorna 200 com token de admin.
Impact: Qualquer instância populada com `seed.py` (o README manda rodar o seed antes do primeiro boot) tem um administrador com senha pública.
Recommendation: Ler as senhas de teste de variáveis de ambiente ou gerá-las aleatoriamente no seed, e não versionar credenciais. Ver playbook AP-03.

### F-02 [CRITICAL] Escrita e exclusão de tasks e categorias sem autenticação
Catalog: AP-04
File:
- routes/task_routes.py:18-20 (POST /tasks)
- routes/task_routes.py:23-25 (PUT /tasks/<id>)
- routes/task_routes.py:28-31 (DELETE /tasks/<id>)
- routes/category_routes.py:13-15 (POST /categories)
- routes/category_routes.py:18-20 (PUT /categories/<id>)
- routes/category_routes.py:23-26 (DELETE /categories/<id>)
Evidence:
```python
@task_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
```
Description: Nenhuma dessas rotas verifica identidade. Qualquer cliente anônimo cria, altera e apaga tasks e categorias, inclusive as de outros usuários. Verificado: `DELETE /tasks/10` anônimo retorna 200; `POST /categories` anônimo retorna 201; `DELETE /categories/1` anônimo apagou a categoria que tinha 5 tasks.
Impact: Destruição de dados e adulteração do conteúdo de qualquer usuário sem credenciais.
Recommendation: Exigir autenticação em todas as rotas de escrita. Tasks com dono aplicam a regra de dono ou admin, e categorias (recurso compartilhado) exigem admin. Ver playbook AP-04.

### F-03 [HIGH] Leitura de dados pessoais e de tarefas sem autenticação
Catalog: AP-04
File:
- routes/user_routes.py:9-11 (GET /users)
- routes/user_routes.py:14-16 (GET /users/<id>)
- routes/user_routes.py:37-39 (GET /users/<id>/tasks)
- routes/report_routes.py:8-10 (GET /reports/summary)
- routes/report_routes.py:13-15 (GET /reports/user/<id>)
- routes/task_routes.py:8-15 (GET /tasks, GET /tasks/<id>)
- routes/task_routes.py:34-41 (GET /tasks/search, GET /tasks/stats)
Evidence:
```python
@user_bp.route("/users", methods=["GET"])
def list_users():
    return jsonify(user_controller.list_users()), 200
```
Description: Leitura sem autenticação de e-mails, papéis, tasks e relatórios de todos os usuários. Não há exposição de senha (o hash fica de fora do `to_dict`). Verificado: `GET /users` anônimo retorna 200 com e-mails de todas as contas. Severidade HIGH pela regra do AP-04, já que a leitura não é administrativa.
Impact: Enumeração de contas e vazamento de dados pessoais (e-mail) e de conteúdo de tarefas.
Recommendation: Exigir autenticação nas leituras; `GET /users` e `GET /reports/summary` restritos a admin, e o restante ao próprio dono. Ver playbook AP-04.

### F-04 [HIGH] Acoplamento forte: SMTP instanciado no método de negócio e seed dependente do app global
Catalog: AP-08
File:
- services/notification_service.py:25
- seed.py:4
Evidence:
```python
with smtplib.SMTP(self.host, self.port) as server:
```
Description: `send_email` cria a conexão SMTP dentro do método, sem injeção. O `seed.py` importa o `app` global (`from app import app`), então não consegue rodar com outra configuração sem alterar o import. O módulo de notificação não é usado (ver F-07), mas a instanciação dentro do método permanece.
Impact: Testar envio de e-mail exige SMTP real, e o seed não pode usar um banco de teste sem editar o código.
Recommendation: Receber o cliente SMTP por construtor e chamar `create_app(config)` no seed. Ou remover o módulo morto (F-07). Ver playbook AP-08.

### F-05 [MEDIUM] Validação de tipo ausente em campos de texto
Catalog: AP-12
File:
- validators/task_validator.py:31-32
- validators/category_validator.py:13
- validators/category_validator.py:26-27
Evidence:
```python
if "description" in data:
    cleaned["description"] = data["description"]
```
Description: `description` (task e categoria) e `name` (categoria) são aceitos sem checagem de tipo. Verificado: `PUT /tasks/1` com `{"description": ["x"]}` retorna 500 (`Erro interno`), e o mesmo ocorre em `PUT /categories/1`. `POST /categories` com `{"name": 123}` retorna 201 e grava `"123"`. Criação e atualização também divergem: o update de categoria checa `name` vazio, mas não o tipo.
Impact: Entradas inválidas viram 500 em vez de 400, e o contrato de erro fica inconsistente.
Recommendation: Validador único por entidade, com checagem de tipo (string) para todos os campos de texto, usado em create e update. Ver playbook AP-12.

### F-06 [MEDIUM] Lógica de contagem e atraso duplicada entre Python e SQL
Catalog: AP-16
File:
- services/report_service.py:63
- services/report_service.py:70-72
- services/report_service.py:100-101
- models/task.py:26-28
- models/task.py:53-54
Evidence:
```python
def _count_status(tasks, status):
    return sum(1 for task in tasks if task.status == status)
```
Description: A contagem por status existe em duas versões: `Task.count_by_status()` (SQL com GROUP BY, models/task.py:64-68) e `_count_status` (Python sobre a lista carregada) usado em `user_report`. A regra de "atrasada" está em `Task.is_overdue()` (models/task.py:26-28) e em `Task.overdue_filter()` (models/task.py:53-54), que a repete em SQL.
Impact: Alterar a regra ou o conjunto de status exige mexer em dois lugares, com risco de divergência entre o relatório por usuário e o resumo.
Recommendation: Centralizar a contagem e o filtro de atraso no model e reutilizá-los nos dois caminhos. Ver playbook AP-16.

### F-07 [LOW] Código morto: módulo de notificação e configuração SMTP não usados
Catalog: AP-20
File:
- services/notification_service.py:1-52
- services/notification_service.py:19-21
- config/settings.py:32-35
Evidence:
```python
class NotificationService:
    """Envio de notificações por email. Credenciais injetadas (ver from_config)."""
```
Description: `NotificationService` nunca é importado (verificado por busca em todo o projeto). As variáveis `SMTP_*` de `Settings` são usadas somente por `from_config`. Não há imports sem uso fora dos casos intencionais já documentados (`noqa` em `app.py:6` e reexportação em `models/__init__.py`).
Impact: Código que parece uma camada de notificação existente, mas não funciona no fluxo da aplicação. Adiciona dependências de configuração sem efeito.
Recommendation: Remover o módulo e as variáveis `SMTP_*` enquanto não houver caso de uso, ou integrá-lo a uma rota com injeção. Ver playbook AP-20.

## Deprecated APIs
None detected. Verificado: nenhuma chamada a `datetime.utcnow()` (a única ocorrência é um docstring em `utils/datetime_utils.py:7`); nenhum `Model.query.get` nem `Query.get` (busca por `.query.get` vazia; o código usa `db.session.get`); `pyflakes` sem avisos de API. Sem `distutils`, `imp` ou `pkg_resources`.

## Architecture Overview
Current:  MVC / camadas completas. A refatoração anterior criou config, controllers, validators, middlewares e composition root. Resíduos: módulo de notificação morto (F-07) e validação de tipo incompleta (F-05).
Target:   MVC — `config/` (env), `models/` (entidades + regras de domínio), `controllers/` (orquestração), `validators/` (validação única), `routes/` (blueprints finos), `middlewares/` (auth por dono ou admin, error handler), `create_app()` como composition root.
Key moves:
- Autenticação nas rotas de escrita e leitura de tasks e categorias (F-02, F-03).
- Senhas de teste do seed via ambiente ou geradas (F-01).
- Validador de tipo para campos de texto em create e update (F-05).
- Unificar contagem e filtro de atraso no model (F-06).
- Remover o módulo de notificação morto ou injetar o SMTP (F-04, F-07).

================================
Total: 7 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
