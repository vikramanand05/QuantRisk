#!/bin/sh
set -eu
command -v cmake
command -v c++
cmake -S cpp -B build -GNinja -DCMAKE_BUILD_TYPE=Release -DPython_EXECUTABLE="$(command -v python)"
cmake --build build -j 3
ctest --test-dir build --output-on-failure
cmake --install build --prefix "$(pwd)/src"
