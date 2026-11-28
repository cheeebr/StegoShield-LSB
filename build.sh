#!/usr/bin/env bash
set -euo pipefail

mkdir -p build

echo "[1/2] Сборка консольного приложения build/stegoshield_cli (Linux, C++17)..."
g++ -std=c++17 -O2 -Wall -Wextra \
  src/record.cpp src/auth.cpp src/storage.cpp src/stego.cpp src/analysis.cpp \
  src/menu.cpp src/main.cpp \
  -o build/stegoshield_cli

echo "[2/2] Сборка автотестов build/stegoshield_tests (К01-К12)..."
g++ -std=c++17 -O2 -Wall -Wextra \
  src/record.cpp src/auth.cpp src/storage.cpp src/stego.cpp src/analysis.cpp \
  tests/test_runner.cpp \
  -o build/stegoshield_tests

echo "Готово! Запуск: ./build/stegoshield_cli и ./build/stegoshield_tests"
