#!/bin/bash
# start_smolvlm_server.sh - Script to download and start the SmolVLM server using CMake build

# Check if llama.cpp is already installed
if [ ! -d "llama.cpp" ]; then
    echo "Installing llama.cpp..."
    git clone https://github.com/ggml-org/llama.cpp
    cd llama.cpp
    
    # Use CMake build process
    echo "Building llama.cpp with CMake..."
    mkdir -p build
    cd build
    cmake .. -DGGML_CUDA=ON
    cmake --build . --config Release
    
    cd ../..
else
    echo "llama.cpp already installed. Updating and rebuilding..."
    cd llama.cpp
    git pull
    
    # Clean and rebuild with CMake
    echo "Rebuilding llama.cpp with CMake..."
    mkdir -p build
    cd build
    cmake .. -DGGML_CUDA=ON
    cmake --build . --config Release
    
    cd ../..
fi

echo "Starting SmolVLM server..."
echo "The server will be available at http://localhost:8081"
echo "Press Ctrl+C to stop the server"

# Starting the server - try to find the server executable in multiple possible locations
cd llama.cpp

# Find the server executable
SERVER_EXEC=""
if [ -f "./build/bin/llama-server" ]; then
    SERVER_EXEC="./build/bin/llama-server"
elif [ -f "./build/server" ]; then
    SERVER_EXEC="./build/server"
elif [ -f "./build/Release/server" ]; then
    SERVER_EXEC="./build/Release/server"
else
    echo "Error: Cannot find server executable. Here are the files in the build directory:"
    find ./build -type f -executable | grep -E "server|llama"
    echo "Please update this script with the correct path to the server executable."
    exit 1
fi

echo "Found server executable at: $SERVER_EXEC"
echo "Starting server..."

# Run the server with SmolVLM model
$SERVER_EXEC -hf ggml-org/SmolVLM-500M-Instruct-GGUF -ngl 20 --port 8081
