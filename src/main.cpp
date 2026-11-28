#include "auth.h"
#include "menu.h"
#include "storage.h"

#include <iostream>
#include <stdexcept>
#include <string>

#ifdef _WIN32
#include <direct.h>
#include <windows.h>
#else
#include <sys/stat.h>
#endif

using namespace std;

void EnsureDataDir(const string& dir) {
#ifdef _WIN32
    _mkdir(dir.c_str());
#else
    mkdir(dir.c_str(), 0755);
#endif
}

int main() {
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
#endif

    try {
        string dataDir = "data";
        EnsureDataDir(dataDir);

        AuthManager auth(dataDir + "/auth.dat");
        RecordStorage storage(dataDir + "/records.bin", dataDir + "/selected.bin");
        RunProgram(dataDir, auth, storage);
        return 0;
    } catch (const runtime_error& e) {
        cerr << "Критическая ошибка: " << e.what() << endl;
        return 1;
    }
}
