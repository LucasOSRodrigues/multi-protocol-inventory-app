FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Generate gRPC stubs from the .proto file
RUN python -m grpc_tools.protoc \
        -I app/grpc \
        --python_out=app/grpc \
        --grpc_python_out=app/grpc \
        app/grpc/inventory.proto

EXPOSE 8080 50051

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
