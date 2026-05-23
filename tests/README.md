# Testes automatizados — Sistema RAG

## Instalação

```bash
pip install pytest pytest-django pytest-cov factory-boy
```

## Estrutura

```
tests/
├── conftest.py               # fixtures compartilhadas (user, document, mocks)
├── test_views.py             # testes das views (API endpoints)
├── test_tasks.py             # testes das Celery tasks
└── test_serializers_models.py # testes de serializers e models
```

## Configuração

1. Ajuste `DJANGO_SETTINGS_MODULE` no `pytest.ini` para o seu módulo de settings.
2. Ajuste as URLs base em `test_views.py` (`DOCUMENT_LIST_URL`, `QUERY_LIST_URL`)
   se o seu `urls.py` usar prefixos diferentes.
3. Ajuste os imports (`from documents.models import ...`) se o app tiver outro nome.

## Executar

```bash
# Todos os testes
pytest

# Com cobertura
pytest --cov=documents --cov-report=term-missing

# Só views
pytest tests/test_views.py -v

# Só tasks
pytest tests/test_tasks.py -v

# Excluir testes lentos
pytest -m "not slow"
```

## O que é testado

### Views (test_views.py)

| Cenário                             | Status esperado   |
| ----------------------------------- | ----------------- |
| Requisição sem autenticação         | 401               |
| Listar documentos de outro usuário  | isolado           |
| Upload dispara task Celery          | `delay()` chamado |
| Nome de arquivo longo é truncado    | 201               |
| Query em documento não indexado     | 400               |
| Query com pergunta curta (<3 chars) | 400               |
| Deletar documento de outro usuário  | 404               |

### Tasks (test_tasks.py)

| Cenário                | Resultado esperado                |
| ---------------------- | --------------------------------- |
| Document inexistente   | retorna `None` sem exceção        |
| Indexação bem-sucedida | status → INDEXED, chunk_count > 0 |
| Erro no PDF reader     | status → FAILED                   |
| Páginas em branco      | `upsert` não chamado              |
| Query bem-sucedida     | status → done, answer salvo       |
| Query com erro         | status → error, mensagem salva    |

### Serializers & Models (test_serializers_models.py)

- Campos obrigatórios e validação de comprimento
- Campos read-only não aceitos em write
- UUIDs, defaults, cascade delete, ordenação
