# SADHI - API REST de estudo (Meta 1 / Atividade 4)

Projeto de estudo com Django REST Framework: autenticação por token, CRUD,
importação em lote, exportação versionada e documentação OpenAPI.

## Executar

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python manage.py makemigrations horarios
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

- Swagger UI:  http://localhost:8000/api/docs/
- ReDoc:       http://localhost:8000/api/redoc/
- Esquema:     http://localhost:8000/api/schema/

## Obter token e consumir

    curl -X POST http://localhost:8000/api/v1/auth/token/ \
         -H "Content-Type: application/json" \
         -d '{"username":"admin","password":"SUA_SENHA"}'

    curl http://localhost:8000/api/v1/docentes/ -H "Authorization: Token <chave>"

## Testes

    python manage.py test

## Gerar o esquema OpenAPI a partir do código

    python manage.py spectacular --file openapi.generated.yaml

`openapi.yaml` é o contrato escrito à mão (design-first); comparar com o
gerado para detectar divergências.
