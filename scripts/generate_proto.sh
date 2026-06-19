set -euo pipefail

GRPC_DIR="app/grpc"

python -m grpc_tools.protoc \
    -I "$GRPC_DIR" \
    --python_out="$GRPC_DIR" \
    --grpc_python_out="$GRPC_DIR" \
    "$GRPC_DIR/inventory.proto"

echo "Proto stubs generated in $GRPC_DIR"
