# RAG Enterprise

Sistema de busca semântica em documentos PDF usando **Retrieval-Augmented Generation (RAG)** com LLM local via Ollama.

---

## Stack

| Componente               | Tecnologia                       |
| ------------------------ | -------------------------------- |
| API                      | Django 5 + Django REST Framework |
| Autenticação             | JWT (SimpleJWT)                  |
| Processamento assíncrono | Celery + Redis                   |
| Banco relacional         | PostgreSQL                       |
| Banco vetorial           | Qdrant                           |
| Embeddings               | `nomic-embed-text` via Ollama    |
| LLM                      | `llama3.2:3b` via Ollama         |
| Containerização          | Docker + Docker Compose          |

---

## Arquitetura

```
┌─────────────────────────────────────────────────────────────┐
│  ESTEIRA DE INGESTÃO (assíncrona)                           │
│                                                             │
│  Upload PDF ──► Django API ──► Celery Worker                │
│                    │               │                        │
│               Postgres         1. Extrai texto (pypdf)      │
│             (metadados)        2. Chunking (LangChain)      │
│                                3. Embeddings (Ollama)       │
│                                4. Salva vetores             │
│                                        │                    │
│                                      Qdrant                 │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  ESTEIRA DE QUERY (tempo real)                              │
│                                                             │
│  Pergunta ──► Django API                                    │
│                   │                                         │
│       1. Embedding da pergunta (Ollama)                     │
│       2. Busca por similaridade no Qdrant                   │
│       3. Monta prompt com contexto encontrado               │
│       4. Envia para o LLM (Ollama llama3.2:3b)             │
│                   │                                         │
│            Resposta + Fontes (página de origem)             │
└─────────────────────────────────────────────────────────────┘
```

---

## Requisitos

- [Docker](https://docs.docker.com/get-docker/) + [Docker Compose](https://docs.docker.com/compose/)
- ~8 GB de RAM disponível (LLM + embedding model em memória)
- ~4 GB de espaço em disco (modelos Ollama)

> **GPU NVIDIA (opcional):** descomente o bloco `deploy` do serviço `ollama` no `docker-compose.yml` para acelerar inferência.

---

## Instalação

### 1. Clone e configure o ambiente

```bash
git clone <repo-url>
cd rag-enterprise

cp .env.example .env
```

Edite o `.env` e defina ao menos:

```env
SECRET_KEY=sua-chave-secreta-aqui
POSTGRES_DB=rag_db
POSTGRES_USER=rag_user
POSTGRES_PASSWORD=senha-forte-aqui
```

### 2. Suba os containers

```bash
docker compose up -d --build
```

### 3. Baixe os modelos Ollama

Aguarde o container `ollama` inicializar (~10 segundos) e então execute:

```bash
# Modelo de embeddings (~274 MB)
docker compose exec ollama ollama pull nomic-embed-text

# Modelo LLM leve (~2 GB)
docker compose exec ollama ollama pull llama3.2:3b
```

> Os modelos são baixados uma única vez e ficam persistidos no volume `ollama_data`.

### 4. Verifique os serviços

```bash
docker compose ps
```

Todos os serviços devem estar com status `running`:

```
NAME          STATUS
rag-web       running  → http://localhost:8000
rag-celery    running
rag-db        running
rag-redis     running
rag-qdrant    running  → http://localhost:6333
rag-ollama    running  → http://localhost:11434
```

---

## Uso da API

### Base URL

```
http://localhost:8000/api
```

---

### Autenticação

#### Registrar usuário

```http
POST /api/auth/register/
Content-Type: application/json

{
  "username": "joao",
  "email": "joao@empresa.com",
  "password": "senha12345"
}
```

#### Obter tokens JWT

```http
POST /api/auth/token/
Content-Type: application/json

{
  "username": "joao",
  "password": "senha12345"
}
```

Resposta:

```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5..."
}
```

> O token `access` expira em **1 hora**. O token `refresh` expira em **7 dias**.

#### Renovar access token

```http
POST /api/auth/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5..."
}
```

---

> Todas as rotas abaixo exigem o header:
>
> ```
> Authorization: Bearer <access_token>
> ```

---

### Documentos

#### Fazer upload de PDF

```http
POST /api/documents/
Content-Type: multipart/form-data

title: Contrato de Prestação de Serviços 2024
file: <arquivo.pdf>
```

Resposta `201 Created`:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Contrato de Prestação de Serviços 2024",
  "status": "PENDING",
  "page_count": null,
  "chunk_count": null,
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

O processamento ocorre em background via Celery. O campo `status` percorre os seguintes estados:

| Status       | Descrição                                   |
| ------------ | ------------------------------------------- |
| `PENDING`    | Upload recebido, aguardando worker          |
| `PROCESSING` | Worker extraindo texto e gerando embeddings |
| `INDEXED`    | Pronto para consultas                       |
| `FAILED`     | Erro no processamento (tente novamente)     |

#### Listar documentos

```http
GET /api/documents/
```

Resposta:

```json
{
  "count": 2,
  "results": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "Contrato de Prestação de Serviços 2024",
      "status": "INDEXED",
      "page_count": 42,
      "chunk_count": 187,
      "created_at": "2024-01-15T10:30:00Z",
      "updated_at": "2024-01-15T10:32:14Z"
    }
  ]
}
```

#### Consultar status de um documento

```http
GET /api/documents/{id}/
```

#### Deletar documento

```http
DELETE /api/documents/{id}/
```

---

### Consultas RAG (Busca Semântica)

Só disponível para documentos com `status: INDEXED`.

```http
POST /api/documents/{id}/query/
Content-Type: application/json

{
  "question": "Qual é o prazo de vigência do contrato?"
}
```

Resposta:

```json
{
  "answer": "O contrato tem vigência de 12 meses, iniciando em 1º de janeiro de 2024 e encerrando em 31 de dezembro de 2024, conforme disposto na Cláusula 3, Seção 3.1.",
  "sources": [
    {
      "text": "3.1 VIGÊNCIA. O presente contrato terá vigência de 12 (doze) meses, com início em 01 de janeiro de 2024...",
      "page": 8
    },
    {
      "text": "As partes poderão renovar o contrato por igual período mediante notificação prévia de 30 dias...",
      "page": 9
    }
  ]
}
```

> O campo `sources` retorna os trechos exatos do PDF usados para formular a resposta, com o número da página de origem.

---

## Monitoramento

### Logs do Celery (processamento de PDFs)

```bash
docker compose logs -f celery
```

### Interface do Qdrant (banco vetorial)

```
http://localhost:6333/dashboard
```

### Django Admin

```
http://localhost:8000/admin
```

Crie um superusuário:

```bash
docker compose exec web python manage.py createsuperuser
```

---

## Desenvolvimento

### Executar comandos Django

```bash
docker compose exec web python manage.py <comando>
```

### Criar migrações após alterar models

```bash
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate
```

### Rodar testes

```bash
docker compose exec web python manage.py test
```

### Rebuild após alterar requirements.txt

```bash
docker compose up -d --build
```

---

## Estrutura do Projeto

```
.
├── config/
│   ├── settings/
│   │   ├── base.py          # Configurações compartilhadas
│   │   └── dev.py           # Overrides de desenvolvimento
│   ├── celery.py            # Configuração do Celery
│   └── urls.py              # Rotas raiz
├── documents/
│   ├── models.py            # Model Document
│   ├── serializers.py       # Serializers DRF
│   ├── views.py             # Views da API
│   ├── urls.py              # Rotas de documentos
│   ├── tasks.py             # Task Celery de ingestão
│   └── services/
│       ├── embedding.py     # Geração de embeddings via Ollama
│       ├── vectorstore.py   # CRUD no Qdrant
│       └── rag.py           # Pipeline de query RAG
├── users/
│   ├── serializers.py       # Serializer de registro
│   ├── views.py             # View de registro
│   └── urls.py              # Rotas de autenticação
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Variáveis de Ambiente

| Variável                 | Padrão                 | Descrição                          |
| ------------------------ | ---------------------- | ---------------------------------- |
| `SECRET_KEY`             | —                      | Chave secreta Django (obrigatório) |
| `POSTGRES_DB`            | `rag_db`               | Nome do banco                      |
| `POSTGRES_USER`          | `rag_user`             | Usuário do banco                   |
| `POSTGRES_PASSWORD`      | —                      | Senha do banco (obrigatório)       |
| `POSTGRES_HOST`          | `db`                   | Host do banco                      |
| `CELERY_BROKER_URL`      | `redis://redis:6379/0` | URL do broker                      |
| `CELERY_RESULT_BACKEND`  | `redis://redis:6379/0` | URL do backend de resultados       |
| `OLLAMA_URL`             | `http://ollama:11434`  | URL do Ollama                      |
| `OLLAMA_EMBEDDING_MODEL` | `nomic-embed-text`     | Modelo de embeddings               |
| `OLLAMA_LLM_MODEL`       | `llama3.2:3b`          | Modelo LLM                         |
| `QDRANT_URL`             | `http://qdrant:6333`   | URL do Qdrant                      |
| `QDRANT_COLLECTION_NAME` | `enterprise_documents` | Nome da coleção vetorial           |

---

## Solução de Problemas

**Celery não processa documentos**

```bash
docker compose restart celery
docker compose logs celery
```

**Ollama demora para responder na primeira query**

> Normal. O modelo é carregado na memória na primeira chamada. Chamadas subsequentes são muito mais rápidas.

**Erro `FAILED` no documento**

```bash
# Veja o motivo no log do worker
docker compose logs celery | grep ERROR
```

**Qdrant sem dados após restart**

> O volume `qdrant_data` persiste os dados. Se foi removido com `docker compose down -v`, reindexe os documentos fazendo upload novamente.

**Trocar o modelo LLM**

Edite o `.env`:

```env
OLLAMA_LLM_MODEL=llama3.2:1b   # mais leve, ~1.3 GB
# ou
OLLAMA_LLM_MODEL=mistral:7b    # mais capaz, ~4.1 GB
```

Depois pull do novo modelo:

```bash
docker compose exec ollama ollama pull llama3.2:1b
docker compose restart web celery
```
