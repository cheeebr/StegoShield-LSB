CXX := g++
CXXFLAGS := -std=c++17 -O2 -Wall -Wextra

CORE_SRCS := \
	src/record.cpp \
	src/auth.cpp \
	src/storage.cpp \
	src/stego.cpp \
	src/analysis.cpp

ifeq ($(OS),Windows_NT)
	EXE := .exe
	MKDIR_BUILD = if not exist build mkdir build
	RM_BUILD = if exist build rmdir /s /q build
else
	EXE :=
	MKDIR_BUILD = mkdir -p build
	RM_BUILD = rm -rf build
endif

CLI_BIN  := build/stegoshield_cli$(EXE)
GUI_BIN  := build/stegoshield_gui$(EXE)
TEST_BIN := build/stegoshield_tests$(EXE)

ifneq ($(OS),Windows_NT)
	QT_PKG := $(shell pkg-config --exists Qt6Widgets 2>/dev/null && echo Qt6Widgets || echo Qt5Widgets)
	QT_CFLAGS := $(shell pkg-config --cflags $(QT_PKG) 2>/dev/null)
	QT_LIBS   := $(shell pkg-config --libs $(QT_PKG) 2>/dev/null)
endif

.PHONY: all cli gui tests run-tests clean

all: cli tests

cli: $(CLI_BIN)

gui: $(GUI_BIN)

tests: $(TEST_BIN)

$(CLI_BIN): $(CORE_SRCS) src/menu.cpp src/main.cpp
	@$(MKDIR_BUILD)
	$(CXX) $(CXXFLAGS) $(CORE_SRCS) src/menu.cpp src/main.cpp -o $(CLI_BIN)

$(GUI_BIN): $(CORE_SRCS) src/gui.cpp src/main_gui.cpp
	@$(MKDIR_BUILD)
	$(CXX) $(CXXFLAGS) -fPIC $(QT_CFLAGS) $(CORE_SRCS) src/gui.cpp src/main_gui.cpp -o $(GUI_BIN) $(QT_LIBS)

$(TEST_BIN): $(CORE_SRCS) tests/test_runner.cpp
	@$(MKDIR_BUILD)
	$(CXX) $(CXXFLAGS) $(CORE_SRCS) tests/test_runner.cpp -o $(TEST_BIN)

run-tests: $(TEST_BIN)
	./$(TEST_BIN)

clean:
	@$(RM_BUILD)
