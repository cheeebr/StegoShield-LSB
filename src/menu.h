#pragma once

#include "auth.h"
#include "storage.h"

#include <string>

// Запуск цикла аутентификации и главного меню программы
void RunProgram(const std::string& dataDir, AuthManager& auth, RecordStorage& storage);
