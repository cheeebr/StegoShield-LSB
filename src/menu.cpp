#include "menu.h"
#include "analysis.h"
#include "record.h"
#include "stego.h"

#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using namespace std;

namespace {

string ReadLine(const string& prompt) {
    cout << prompt << flush;
    string s;
    if (!getline(cin, s)) return "";
    if (!s.empty() && s.back() == '\r') s.pop_back();
    return s;
}

bool AskYesNo(const string& prompt) {
    while (true) {
        string ans = Trim(ReadLine(prompt + " (д/н): "));
        if (ans == "д" || ans == "Д" || ans == "да" || ans == "y" || ans == "Y") return true;
        if (ans == "н" || ans == "Н" || ans == "нет" || ans == "n" || ans == "N" || ans.empty()) return false;
        cout << "Введите «д» (да) или «н» (нет).\n";
    }
}

bool ReadUInt(const string& prompt, uint32_t& out) {
    while (true) {
        string s = Trim(ReadLine(prompt));
        if (s == "q" || s == "отмена") return false;
        try {
            size_t pos = 0;
            unsigned long v = stoul(s, &pos);
            if (pos != s.size()) throw invalid_argument("bad");
            out = static_cast<uint32_t>(v);
            return true;
        } catch (...) {
            cout << "Ошибка: введите целое число >= 0 (или «q» для отмены).\n";
        }
    }
}

bool ReadDouble(const string& prompt, double& out) {
    while (true) {
        string s = Trim(ReadLine(prompt));
        if (s == "q" || s == "отмена") return false;
        for (size_t i = 0; i < s.size(); i++) {
            if (s[i] == ',') s[i] = '.';
        }
        try {
            size_t pos = 0;
            double v = stod(s, &pos);
            if (pos != s.size()) throw invalid_argument("bad");
            out = v;
            return true;
        } catch (...) {
            cout << "Ошибка: введите вещественное число (или «q» для отмены).\n";
        }
    }
}

bool InputRecord(StegoRecord& r) {
    cout << "\n--- Ввод полей записи (введите «q» для отмены) ---\n";
    if (!ReadUInt("ID (ключ > 0): ", r.id)) return false;

    string s = Trim(ReadLine("Имя контейнера: "));
    if (s == "q") return false;
    CopyText(r.containerName, sizeof(r.containerName), s);

    s = Trim(ReadLine("Исходное изображение (.png/.bmp): "));
    if (s == "q") return false;
    CopyText(r.sourceImage, sizeof(r.sourceImage), s);

    s = Trim(ReadLine("Стегоконтейнер (.png/.bmp): "));
    if (s == "q") return false;
    CopyText(r.stegoImage, sizeof(r.stegoImage), s);

    uint32_t m = 1, b = 1, risk = 0;
    if (!ReadUInt("Метод (1=LSB-R посл., 2=LSB-R PRNG, 3=LSB-M ±1): ", m)) return false;
    if (!ReadUInt("Бит на канал (1..4; для LSB-M только 1): ", b)) return false;
    if (!ReadUInt("Ёмкость контейнера (байт): ", r.capacityBytes)) return false;
    if (!ReadUInt("Размер сообщения (байт): ", r.payloadBytes)) return false;
    if (!ReadDouble("MSE (>= 0): ", r.mse)) return false;
    if (!ReadDouble("PSNR (дБ, 0..150): ", r.psnr)) return false;
    if (!ReadDouble("SSIM (-1..1): ", r.ssim)) return false;
    if (!ReadDouble("Chi2 p-value (0..1): ", r.chiSquarePValue)) return false;
    if (!ReadDouble("RS-оценка (0..1): ", r.rsEstimate)) return false;
    if (!ReadUInt("Риск (0=Низкий, 1=Средний, 2=Высокий): ", risk)) return false;

    r.method = static_cast<uint8_t>(m);
    r.bitsPerChannel = static_cast<uint8_t>(b);
    r.riskLevel = static_cast<uint8_t>(risk);
    r.fillRatio = r.capacityBytes > 0 ? static_cast<double>(r.payloadBytes) / r.capacityBytes : 0.0;
    CopyText(r.timestamp, sizeof(r.timestamp), CurrentDateTime());

    ValidateRecord(r);
    return true;
}

bool Authenticate(AuthManager& auth) {
    if (!auth.HasCredentials()) {
        cout << "\n[Первичная настройка учётных данных]\n";
        cout << "Логин от 3 до 63 символов, пароль от 4 до 128 символов (хранится только хеш SHA-256 с солью).\n";
        while (cin.good()) {
            string user = Trim(ReadLine("Логин (или «q» для выхода): "));
            if (user == "q" || user == "выход") return false;
            string p1 = ReadPasswordHidden("Пароль: ");
            string p2 = ReadPasswordHidden("Подтверждение пароля: ");
            if (p1 != p2) {
                cout << "Ошибка: пароли не совпадают.\n";
                continue;
            }
            try {
                auth.SetupCredentials(user, p1);
                cout << "Учётные данные успешно сохранены.\n";
                return true;
            } catch (const runtime_error& e) {
                cout << e.what() << "\n";
            }
        }
        return false;
    }

    cout << "\n[Вход в систему]\n";
    while (cin.good()) {
        string user = Trim(ReadLine("Логин (или «q» для выхода): "));
        if (user == "q" || user == "выход") return false;
        string pass = ReadPasswordHidden("Пароль: ");
        if (auth.VerifyCredentials(user, pass)) {
            cout << "Вход выполнен успешно. Добро пожаловать, " << user << "!\n";
            return true;
        }
        cout << "Ошибка входа: неверные учётные данные. Доступ закрыт.\n";
    }
    return false;
}

void RunStegoMenu(const string& dataDir, RecordStorage& storage) {
    while (cin.good()) {
        cout << "\n------- LSB-СТЕГАНОГРАФИЯ, КАЧЕСТВО И СТЕГОАНАЛИЗ -------\n"
             << "  1 — Сгенерировать тестовый контейнер (256x256 PNG)\n"
             << "  2 — Встроить сообщение, оценить качество и стегоанализ\n"
             << "  3 — Извлечь сообщение из стегоконтейнера (PNG/BMP)\n"
             << "  0 — Назад в главное меню\n"
             << "---------------------------------------------------------\n";
        string cmd = Trim(ReadLine("Команда (0–3): "));
        if (cmd == "0") return;

        try {
            if (cmd == "1") {
                string path = dataDir + "/test_cover.png";
                Image img = GenerateTestCover(256, 256);
                SaveImageRgb(path, img);
                cout << "Тестовый контейнер сохранён: " << path
                     << " (ёмкость при 1 бит/канал: " << CalcCapacityBytes(img, 1) << " байт).\n";
            } else if (cmd == "2") {
                string defIn = dataDir + "/test_cover.png";
                string defOut = dataDir + "/test_stego.png";
                string inPath = Trim(ReadLine("Исходное PNG/BMP [" + defIn + "]: "));
                if (inPath.empty()) inPath = defIn;
                string outPath = Trim(ReadLine("Файл стегоконтейнера [" + defOut + "]: "));
                if (outPath.empty()) outPath = defOut;

                uint32_t method = 1, bits = 1;
                if (!ReadUInt("Метод (1=LSB-R посл., 2=LSB-R PRNG, 3=LSB-M ±1): ", method)) continue;
                if (!ReadUInt("Бит на канал (1..4; для LSB-M только 1): ", bits)) continue;
                string key = "";
                if (method == METHOD_LSBR_PRNG || method == METHOD_LSBM_PM1) {
                    key = ReadLine("Ключ PRNG: ");
                }
                string msg = ReadLine("Секретное сообщение: ");

                Image cover = LoadImageRgb(inPath);
                unique_ptr<LsbCoder> coder = CreateLsbCoder(static_cast<uint8_t>(method));
                Image stego = coder->Embed(cover, msg, static_cast<uint8_t>(bits), key);
                SaveImageRgb(outPath, stego);

                Image reloaded = LoadImageRgb(outPath);
                QualityResult q = EvaluateQuality(cover, reloaded);
                AnalysisResult a = RunSteganalysis(reloaded);

                SaveImageRgb(dataDir + "/last_diff_x64.png", MakeDifferenceMap(cover, reloaded, 64));
                SaveImageRgb(dataDir + "/last_lsb_plane.png", MakeLsbPlane(reloaded));

                uint32_t cap = CalcCapacityBytes(cover, static_cast<uint8_t>(bits));
                double fill = cap > 0 ? static_cast<double>(msg.size()) / cap : 0.0;

                cout << fixed
                     << "\n=== РЕЗУЛЬТАТ ВСТРАИВАНИЯ И ОЦЕНКИ ===\n"
                     << "Метод:         " << MethodToString(static_cast<uint8_t>(method)) << " (" << bits << " бит/кан.)\n"
                     << "Сообщение:     " << msg.size() << " / " << cap << " байт (" << setprecision(2) << fill * 100.0 << "%)\n"
                     << "MSE / RMSE:    " << setprecision(6) << q.mse << " / " << q.rmse << "\n"
                     << "PSNR / SSIM:   " << setprecision(2) << q.psnr << " дБ / " << setprecision(5) << q.ssim << "\n"
                     << "Chi2 p-value:  " << setprecision(4) << a.chiSquarePValue << " (стат.=" << setprecision(2) << a.chiSquareStat << ")\n"
                     << "RS-оценка:     " << setprecision(4) << a.rsEstimate << "\n"
                     << "Уровень риска: " << RiskToString(a.riskLevel) << " — " << a.verdict << "\n";

                StegoRecord rec = CreateEmptyRecord();
                rec.id = storage.NextFreeId();
                CopyText(rec.containerName, sizeof(rec.containerName), "Stego_" + to_string(rec.id));
                CopyText(rec.sourceImage, sizeof(rec.sourceImage), inPath);
                CopyText(rec.stegoImage, sizeof(rec.stegoImage), outPath);
                rec.method = static_cast<uint8_t>(method);
                rec.bitsPerChannel = static_cast<uint8_t>(bits);
                rec.payloadBytes = static_cast<uint32_t>(msg.size());
                rec.capacityBytes = cap;
                rec.fillRatio = fill;
                rec.mse = q.mse;
                rec.psnr = q.psnr;
                rec.ssim = q.ssim;
                rec.chiSquarePValue = a.chiSquarePValue;
                rec.rsEstimate = a.rsEstimate;
                rec.riskLevel = a.riskLevel;

                if (AskYesNo("Сохранить результат в бинарный реестр (ID=" + to_string(rec.id) + ")?")) {
                    storage.AddRecord(rec);
                    cout << "Запись ID=" << rec.id << " сохранена.\n";
                }
            } else if (cmd == "3") {
                string defOut = dataDir + "/test_stego.png";
                string path = Trim(ReadLine("Стегоконтейнер PNG/BMP [" + defOut + "]: "));
                if (path.empty()) path = defOut;

                uint32_t method = 1, bits = 1;
                if (!ReadUInt("Метод (1=LSB-R посл., 2=LSB-R PRNG, 3=LSB-M ±1): ", method)) continue;
                if (!ReadUInt("Бит на канал (1..4): ", bits)) continue;
                string key = "";
                if (method == METHOD_LSBR_PRNG || method == METHOD_LSBM_PM1) {
                    key = ReadLine("Ключ PRNG: ");
                }

                Image stego = LoadImageRgb(path);
                unique_ptr<LsbCoder> coder = CreateLsbCoder(static_cast<uint8_t>(method));
                string text = coder->Extract(stego, static_cast<uint8_t>(bits), key);
                cout << "\n[Извлечённое сообщение (" << text.size() << " байт, CRC-32 корректен)]\n"
                     << text << "\n";
            } else {
                cout << "Неизвестная команда. Введите 0..3.\n";
            }
        } catch (const runtime_error& e) {
            cout << "Ошибка: " << e.what() << "\n";
        }
    }
}

} // namespace

void RunProgram(const string& dataDir, AuthManager& auth, RecordStorage& storage) {
    cout << "==============================================================================\n";
    cout << "  АС «StegoShield LSB» — Стеганографическая защита данных в изображениях\n";
    cout << "  ОС Linux | C++17 | LSB-R / LSB-M | MSE, PSNR, SSIM | Chi2 & RS-стегоанализ\n";
    cout << "==============================================================================\n";

    if (!Authenticate(auth)) {
        cout << "Работа программы завершена.\n";
        return;
    }

    while (cin.good()) {
        cout << "\n----------------------------- ГЛАВНОЕ МЕНЮ -----------------------------\n"
             << "  1  — Создать исходный бинарный файл (data/records.bin)\n"
             << "  2  — Просмотр исходного бинарного файла\n"
             << "  3  — Добавить запись в реестр\n"
             << "  4  — Изменить запись по ключу (ID)\n"
             << "  5  — Удалить запись по ключу (ID)\n"
             << "  6  — Поиск записи по ключу (ID)\n"
             << "  7  — Сортировка записей\n"
             << "  8  — Фильтрация записей\n"
             << "  9  — Сформировать второй файл (надёжные стегоконтейнеры)\n"
             << "  10 — Просмотр второго бинарного файла (data/selected.bin)\n"
             << "  11 — LSB-стеганография, оценка качества и стегоанализ (PNG/BMP)\n"
             << "  0  — Выход из программы\n"
             << "------------------------------------------------------------------------\n";

        string cmd = Trim(ReadLine("Введите номер команды (0–11): "));
        if (!cin.good() || cmd == "0") {
            cout << "Все файловые операции завершены. Выход из АС «StegoShield LSB».\n";
            break;
        }

        try {
            if (cmd == "1") {
                if (!storage.FileExists(storage.GetSourcePath()) ||
                    AskYesNo("Исходный файл уже существует. Пересоздать пустым?")) {
                    storage.CreateEmptyFile(storage.GetSourcePath());
                    cout << "Исходный файл создан (0 записей).\n";
                }
            } else if (cmd == "2") {
                cout << "\n[Исходный бинарный файл: " << storage.GetSourcePath() << "]\n";
                storage.PrintFile(storage.GetSourcePath());
            } else if (cmd == "3") {
                StegoRecord r = CreateEmptyRecord();
                if (InputRecord(r)) {
                    storage.AddRecord(r);
                    cout << "Запись ID=" << r.id << " добавлена.\n";
                } else {
                    cout << "Добавление отменено.\n";
                }
            } else if (cmd == "4") {
                uint32_t id = 0;
                if (!ReadUInt("ID записи для изменения: ", id)) continue;
                StegoRecord cur = {};
                if (!storage.FindById(id, cur)) {
                    cout << "Запись ID=" << id << " не найдена.\n";
                    continue;
                }
                PrintTableHeader();
                PrintRecordRow(cur);
                StegoRecord edited = cur;
                if (InputRecord(edited) && AskYesNo("Подтвердить изменение записи?")) {
                    storage.UpdateRecord(id, edited);
                    cout << "Запись изменена.\n";
                } else {
                    cout << "Изменение отменено. Файл не изменён.\n";
                }
            } else if (cmd == "5") {
                uint32_t id = 0;
                if (!ReadUInt("ID записи для удаления: ", id)) continue;
                StegoRecord cur = {};
                if (!storage.FindById(id, cur)) {
                    cout << "Запись ID=" << id << " не найдена.\n";
                    continue;
                }
                PrintTableHeader();
                PrintRecordRow(cur);
                if (AskYesNo("Подтвердить удаление записи ID=" + to_string(id) + "?")) {
                    storage.DeleteRecord(id);
                    cout << "Запись удалена.\n";
                } else {
                    cout << "Удаление отменено. Файл не изменён.\n";
                }
            } else if (cmd == "6") {
                uint32_t id = 0;
                if (!ReadUInt("Введите ключ поиска (ID): ", id)) continue;
                StegoRecord found = {};
                if (storage.FindById(id, found)) {
                    cout << "\n[Результат поиска по ключу ID=" << id << "]\n";
                    PrintTableHeader();
                    PrintRecordRow(found);
                } else {
                    cout << "Запись с ключом ID=" << id << " не найдена.\n";
                }
            } else if (cmd == "7") {
                cout << "Поля: 0=ID, 1=Контейнер, 2=Метод, 3=Байт, 4=PSNR, 5=SSIM, 6=Chi2, 7=RS, 8=Риск\n";
                uint32_t f = 0, dir = 1;
                if (!ReadUInt("Поле (0..8): ", f) || f > 8) continue;
                if (!ReadUInt("Направление (1=возрастание, 2=убывание): ", dir)) continue;
                vector<StegoRecord> list = storage.GetSorted(storage.GetSourcePath(), static_cast<int>(f), dir == 1);
                if (list.empty()) {
                    cout << "Записей нет.\n";
                } else {
                    PrintTableHeader();
                    for (size_t i = 0; i < list.size(); i++) PrintRecordRow(list[i]);
                }
            } else if (cmd == "8") {
                bool useM = false, useP = false, useR = false;
                uint32_t m = 1, r = 2;
                double minP = 0.0;
                if (AskYesNo("Фильтровать по методу LSB?")) { useM = ReadUInt("Метод (1..3): ", m); }
                if (AskYesNo("Задать минимальный PSNR?")) { useP = ReadDouble("Мин. PSNR: ", minP); }
                if (AskYesNo("Ограничить максимальный риск?")) { useR = ReadUInt("Макс. риск (0..2): ", r); }
                vector<StegoRecord> list = storage.GetFiltered(
                    storage.GetSourcePath(), useM, static_cast<uint8_t>(m), useP, minP, useR, static_cast<uint8_t>(r));
                if (list.empty()) {
                    cout << "Подходящих записей не найдено.\n";
                } else {
                    PrintTableHeader();
                    for (size_t i = 0; i < list.size(); i++) PrintRecordRow(list[i]);
                }
            } else if (cmd == "9") {
                int cnt = storage.BuildSecondFile();
                cout << "Второй файл сформирован (" << storage.GetSecondPath()
                     << "). Отобрано надёжных записей: " << cnt
                     << ". Исходный файл не изменён.\n";
            } else if (cmd == "10") {
                cout << "\n[Второй бинарный файл: " << storage.GetSecondPath() << "]\n";
                storage.PrintFile(storage.GetSecondPath());
            } else if (cmd == "11") {
                RunStegoMenu(dataDir, storage);
            } else {
                cout << "Ошибка: неизвестная команда «" << cmd << "». Введите число от 0 до 11.\n";
            }
        } catch (const runtime_error& e) {
            cout << "Ошибка: " << e.what() << "\n";
        }
    }
}
