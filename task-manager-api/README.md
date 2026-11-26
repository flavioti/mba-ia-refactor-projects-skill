# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: ajuste SECRET_KEY, HOST, PORT etc.
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias. As senhas dos usuários de exemplo vêm de `SEED_ADMIN_PASSWORD`, `SEED_USER_PASSWORD` e `SEED_MANAGER_PASSWORD` (ver `.env.example`); se não definidas, o seed gera senhas aleatórias e as imprime uma vez.

## Autenticação

`POST /login` retorna um `token` assinado. Envie-o como `Authorization: Bearer <token>`. Sem token válido, as rotas protegidas retornam `401`.

| Operação | Quem pode |
|---|---|
| Listar tasks, buscar, estatísticas, ver/criar/alterar/apagar task | autenticado; usuário comum só vê as próprias tasks (admin vê todas) |
| Criar/alterar/apagar categoria | admin |
| Listar todos os usuários, relatório geral (`/reports/summary`) | admin |
| Ver usuário, ver tasks de um usuário, relatório de um usuário | o próprio usuário ou admin |
| Alterar usuário (`PUT /users/<id>`) | o próprio usuário ou admin; `role` e `active` só admin |
| Apagar usuário (`DELETE /users/<id>`) | admin |
| Criar usuário com `role` diferente de `user` | admin |

Leituras de categorias, `/health` e `POST /login` são públicas.

## Estrutura

```
app.py            # composition root (create_app) e entry point
config/           # settings (variáveis de ambiente) e constantes de domínio
models/           # entidades SQLAlchemy e consultas agregadas
validators/       # validação de payloads
controllers/      # fluxo da aplicação
services/         # relatórios e notificações
routes/           # blueprints (camada de rotas)
middlewares/      # error handler central e autenticação
utils/            # utilitários de data/percentual
seed.py           # dados iniciais
```
