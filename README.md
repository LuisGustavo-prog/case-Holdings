# API de Cobranças Pix

API back-end em Python para criar, consultar, listar e cancelar cobranças Pix. Os pagamentos são registrados localmente e podem ser enviados ao sandbox do Juntos Se Faz ou ao provedor mock para desenvolvimento.

## Tecnologias

- Python 3.12, FastAPI e Pydantic v2
- SQLAlchemy 2 e SQLite
- httpx
- pytest
- Docker e Docker Compose

## Arquitetura

- **API:** recebe e valida requisições HTTP, documenta as rotas e converte exceções em respostas HTTP.
- **Controller:** aplica as regras de pagamento e coordena o repositório e o gateway.
- **Database:** contém o modelo, a sessão, a inicialização do SQLite e o repositório de pagamentos.
- **Gateway:** define a interface do provedor, o mock local e o cliente do Juntos Se Faz.
- **Domain:** define os estados do pagamento e as transições permitidas, sem depender de frameworks.
- **Core:** reúne as configurações de ambiente e as exceções compartilhadas.

O fluxo principal é `router → controller → repository e gateway`. A API pode depender do controller, de `core` e de `domain`; o controller pode depender do banco, do gateway, de `core` e de `domain`. Database e gateway não dependem da API nem do controller. Domain e core não dependem das outras camadas.

## Instalação e execução local

Requer Python 3.12. No Windows PowerShell:

```powershell
py -3.12 -m venv .venv
./.venv/Scripts/Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

No Prompt de Comando (CMD):

```cmd
py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements-dev.txt
copy .env.example .env
uvicorn app.main:app --reload
```

Sem um arquivo `.env`, os padrões também selecionam o mock. Ao iniciar, a aplicação cria automaticamente a pasta do arquivo SQLite e as tabelas. O padrão é `data/payments.db`; não é necessário preparar o banco manualmente.

## Docker Compose

Com Docker instalado, suba a API com:

```bash
docker compose up --build
```

O Compose funciona sem `.env` e usa `PAYMENT_PROVIDER=mock`. O serviço `api` é o único container; o arquivo SQLite persiste em `data/payments.db` no workspace, acessível pelo Docker e por uma ferramenta SQLite na IDE. A pasta `data` é ignorada pelo Git.

Para confirmar que o arquivo e a tabela existem:

```bash
docker compose exec api python -c "import sqlite3; db=sqlite3.connect('/app/data/payments.db'); print(db.execute(\"select name from sqlite_master where type='table' and name='payments'\").fetchone())"
```

Para usar o cliente do staging, copie `.env.example` para `.env`, preencha `JUNTOSSEFAZ_TOKEN` e configure `PAYMENT_PROVIDER=juntossefaz`. Sem token, a aplicação falha ao iniciar com uma mensagem clara.

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `PAYMENT_PROVIDER` | `mock` | Provedor: `mock` ou `juntossefaz`. |
| `JUNTOSSEFAZ_BASE_URL` | `https://www.juntosefaz.com.br/gateway/api/v1` | URL base do staging. |
| `JUNTOSSEFAZ_TOKEN` | vazio | Token secreto enviado no header Bearer. |
| `GATEWAY_TIMEOUT_SECONDS` | `10` | Tempo limite das chamadas ao provedor. |
| `DATABASE_URL` | `sqlite:///./data/payments.db` | URL do banco SQLite. |
| `ALLOW_STATUS_SIMULATION` | `true` | Permite enviar `simulate_status` para testar estados. Quando `false`, uma requisição que o informe recebe 422. |

O arquivo `.env` é local e está no `.gitignore`. Não coloque tokens no código ou em commits.

## Pagamentos e integração

O controller cria primeiro um registro local `pending`, usando UUID como identificador e guardando o valor em centavos. Em seguida, envia a cobrança ao gateway com o UUID local como referência e atualiza o pagamento com o identificador externo, o código Pix e o estado retornado. Se a criação falhar, o registro fica `failed` com uma mensagem segura; o endpoint retorna 502 ou 504 e inclui `payment_id` para permitir localizar o registro.

O banco local é a fonte da verdade para consultas. O staging é simulado, não persiste cobranças e seu endpoint de consulta retorna `pending` para qualquer identificador; por isso, a API não consulta o status remoto. O cancelamento só é solicitado para pagamentos locais ainda `pending`, e o estado só muda para `cancelled` depois do sucesso do gateway. Estados finais não podem ser alterados.

O `pix_code` gerado pelo staging não representa uma cobrança pagável. Use somente dados fictícios nos testes.

## Swagger e rotas

Com a API em execução, abra o Swagger UI em [http://localhost:8000/docs](http://localhost:8000/docs). A documentação inclui exemplos de requisição, respostas e códigos HTTP.

- `POST /payments`: cria uma cobrança Pix.
- `GET /payments/{payment_id}`: consulta um pagamento local.
- `GET /payments`: lista pagamentos; aceita `status`, `limit` (1 a 100, padrão 20) e `offset`.
- `POST /payments/{payment_id}/cancel`: cancela um pagamento pendente.

No mock, `simulate_status` permite conferir os estados `pending`, `approved`, `declined` e `failed` sem chamar o staging.

## Testes

Instale as dependências de desenvolvimento e execute:

```bash
python -m pytest -q
```

Os testes usam SQLite em memória, gateways falsos e `httpx.MockTransport`; não precisam de rede nem de token do provedor.

## Uso de inteligência artificial

- **Codex:** usado como assistente de implementação neste repositório, incluindo estrutura, código, testes e documentação.
- **Claude:** usado antes da implementação, para interpretar o enunciado, definir as rotas, a arquitetura em camadas e as decisões da integração, e para escrever o prompt entregue ao Codex. Não escreveu o código deste repositório.

Eu revisei o código e executei os testes automatizados descritos acima. Os testes cobrem as regras de domínio, controllers, rotas, banco e o contrato HTTP do cliente do Juntos Se Faz.

## Limitações da integração

A integração não foi executada contra o staging: não havia token disponível e o acesso depende de credencial paga. O cliente foi validado com testes de contrato locais usando `httpx.MockTransport`, sem chamadas de rede.
