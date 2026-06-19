# Multi-protocol inventory

## Visão geral

Uma única aplicação Python expondo REST, GraphQL, gRPC e WebSocket, compartilhando um estado em memória.

---

## Stack escolhida

| Camada | Lib |
|---|---|
| REST | FastAPI |
| GraphQL | Strawberry |
| gRPC | `grpcio` + `grpcio-tools` |
| WebSocket | WebSockets nativos do FastAPI |
| Containerização | Docker + Docker Compose |

---

## Estrutura de pastas

```
tp3/
├── app/
│   ├── core/
│   │   └── state.py          # estado compartilhado + lock
│   ├── rest/
│   │   └── router.py         # endpoints REST (/items, /purchase, /cancel, /health)
│   ├── graphql/
│   │   └── schema.py         # queries e mutations Strawberry
│   ├── grpc/
│   │   ├── inventory.proto   # contrato gRPC
│   │   ├── inventory_pb2.py  # gerado
│   │   ├── inventory_pb2_grpc.py  # gerado
│   │   └── server.py         # servidor gRPC (sobe em thread separada)
│   ├── websocket/
│   │   └── manager.py        # gerencia conexões e broadcast de eventos
│   └── main.py               # ponto de entrada
├── tests/
│   └── test_rest.py          # testes básicos com httpx
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Como as 4 interfaces se integram

```
main.py
  ├── monta app FastAPI
  │     ├── inclui router REST        -> /items, /purchase, /cancel, /health
  │     ├── inclui router GraphQL     -> /graphql
  │     └── inclui endpoint WebSocket -> /ws
  └── na inicialização, sobe servidor gRPC em asyncio thread

state.py  <- todas as interfaces leem e escrevem aqui
manager.py (websocket) <- chamado por REST, GraphQL e gRPC após mutações
```

Qualquer compra feita por qualquer interface chama `state.purchase()`, que já dispara `manager.broadcast()` para todos os clientes WebSocket conectados.

---

## Portas

| Interface                  | Porta  |
|----------------------------|--------|
| REST + GraphQL + WebSocket | 8080   |
| gRPC                       | 50051  |

---


## Subir com Docker (recomendado)

```bash
docker compose up --build
```

Isso compila a imagem, gera os stubs gRPC e sobe o container.

| Interface  | Endereço                        |
|------------|---------------------------------|
| REST       | http://localhost:8080           |
| GraphQL    | http://localhost:8080/graphql   |
| WebSocket  | ws://localhost:8080/ws          |
| gRPC       | localhost:50051                 |

---

## Rodar com .venv

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
bash scripts/generate_proto.sh
uvicorn app.main:app --port 8080 --reload
```
O script generate_proto.sh roda somente uma vez caso os arquivos já existam.

---

## Rodar localmente

```bash
pip install -r requirements.txt
bash scripts/generate_proto.sh
uvicorn app.main:app --port 8080 --reload
```

---

## Testes

```bash
pytest -v
```

Os testes geram os stubs gRPC automaticamente se não existirem e pulam o servidor gRPC (`SKIP_GRPC=1`).

---

## REST/JSON

### Listar itens
```
GET /items
```

### Consultar item
```
GET /items/{name}
```

### Comprar
```
POST /purchase
Content-Type: application/json

{"item": "monitor", "quantity": 1, "clientId": "cli-01"}
```

### Cancelar
```
POST /cancel
Content-Type: application/json

{"item": "monitor", "quantity": 1, "clientId": "cli-01"}
```

### Health
```
GET /health
```

---

## GraphQL

Acesse o playground em http://localhost:8080/graphql

### Queries
```graphql
query {
  items { name stock }
}

query {
  item(name: "chair") { name stock }
}
```

### Mutations
```graphql
mutation {
  purchase(item: "monitor", quantity: 1, clientId: "cli-01") {
    success message remaining
  }
}

mutation {
  cancel(item: "monitor", quantity: 1, clientId: "cli-01") {
    success message remaining
  }
}
```

---

## gRPC

Usando `grpcurl`:

```bash
# Listar itens
grpcurl -plaintext -proto app/grpc/inventory.proto localhost:50051 inventory.InventoryService/ListItems

# Comprar
grpcurl -plaintext -proto app/grpc/inventory.proto \
  -d '{"item":"monitor","quantity":1,"client_id":"cli-01"}' \
  localhost:50051 inventory.InventoryService/Purchase
```

---

## WebSocket

Conecte em `ws://localhost:8080/ws`. Toda mutação de qualquer interface dispara um evento:

```json
{"event": "stock_update", "item": "monitor", "stock": 1, "origin": "grpc", "action": "purchase", "client_id": "cli-01"}
```

Quando o estoque zera: campo `"alert": "out_of_stock"`. Quando fica baixo (≤ 2): `"alert": "low_stock"`.


---
