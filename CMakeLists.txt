cmake_minimum_required(VERSION 3.16)
project(StegoShieldLSB VERSION 1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(CORE_SRCS
    src/record.cpp
    src/auth.cpp
    src/storage.cpp
    src/stego.cpp
    src/analysis.cpp
)

# Консольная версия и автотесты К01–К12 (всегда собираются без внешних зависимостей)
add_executable(stegoshield_cli ${CORE_SRCS} src/menu.cpp src/main.cpp)
add_executable(stegoshield_tests ${CORE_SRCS} tests/test_runner.cpp)

# Графический интерфейс Linux (автовыбор Qt6 или Qt5)
find_package(Qt6 COMPONENTS Widgets QUIET)
if(Qt6_FOUND)
    add_executable(stegoshield_gui ${CORE_SRCS} src/gui.cpp src/main_gui.cpp)
    target_link_libraries(stegoshield_gui PRIVATE Qt6::Widgets)
else()
    find_package(Qt5 COMPONENTS Widgets QUIET)
    if(Qt5_FOUND)
        add_executable(stegoshield_gui ${CORE_SRCS} src/gui.cpp src/main_gui.cpp)
        target_link_libraries(stegoshield_gui PRIVATE Qt5::Widgets)
    else()
        message(STATUS "Qt5/Qt6 Widgets не найден: собраны только stegoshield_cli и stegoshield_tests. Для GUI установите qtbase5-dev или qt6-base-dev.")
    endif()
endif()
