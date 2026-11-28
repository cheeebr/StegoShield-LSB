#!/usr/bin/env bash
set -euo pipefail

mkdir -p build

if pkg-config --exists Qt6Widgets 2>/dev/null; then
    QT_PKG="Qt6Widgets"
elif pkg-config --exists Qt5Widgets 2>/dev/null; then
    QT_PKG="Qt5Widgets"
else
    echo "Ошибка: не найден пакет Qt5Widgets или Qt6Widgets."
    echo "Установите его на Ubuntu/Debian/Astra Linux командой:"
    echo "  sudo apt update && sudo apt install -y g++ pkg-config qtbase5-dev"
    exit 1
fi

echo "[1/2] Сборка графического приложения build/stegoshield_gui ($QT_PKG)..."
g++ -std=c++17 -O2 -Wall -Wextra -fPIC \
    $(pkg-config --cflags "$QT_PKG") \
    src/record.cpp src/auth.cpp src/storage.cpp src/stego.cpp src/analysis.cpp \
    src/gui.cpp src/main_gui.cpp \
    -o build/stegoshield_gui \
    $(pkg-config --libs "$QT_PKG")

echo "[2/2] Сборка автотестов build/stegoshield_tests (К01-К12)..."
g++ -std=c++17 -O2 -Wall -Wextra \
    src/record.cpp src/auth.cpp src/storage.cpp src/stego.cpp src/analysis.cpp \
    tests/test_runner.cpp \
    -o build/stegoshield_tests

echo "Готово! Запуск GUI: ./build/stegoshield_gui"
