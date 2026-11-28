#include "storage.h"

#include <algorithm>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>

using namespace std;

namespace {

// Подсчёт видимых символов UTF-8 для ровных столбцов кириллицы
size_t Utf8Length(const string& s) {
    size_t n = 0;
    for (size_t i = 0; i < s.size(); i++) {
        unsigned char c = static_cast<unsigned char>(s[i]);
        if ((c & 0xC0u) != 0x80u) n++;
    }
    return n;
}

string Pad(const string& s, size_t width) {
    size_t len = Utf8Length(s);
    if (len >= width) return s + " ";
    return s + string(width - len, ' ');
}

string Fmt(double v, int prec) {
    ostringstream oss;
    oss << fixed << setprecision(prec) << v;
    return oss.str();
}

} // namespace

void PrintTableHeader() {
    cout << Pad("ID", 5)
         << Pad("Контейнер", 18)
         << Pad("Метод", 16)
         << Pad("Бит", 5)
         << Pad("Байт", 8)
         << Pad("Зап.%", 8)
         << Pad("PSNR", 8)
         << Pad("SSIM", 9)
         << Pad("Chi2_p", 8)
         << Pad("RS", 8)
         << Pad("Риск", 10)
         << "Дата/время\n";
    cout << string(122, '-') << "\n";
}

void PrintRecordRow(const StegoRecord& r) {
    string name = r.containerName;
    if (name.size() > 16) name = name.substr(0, 14) + "..";

    cout << Pad(to_string(r.id), 5)
         << Pad(name, 18)
         << Pad(MethodToString(r.method), 16)
         << Pad(to_string(static_cast<int>(r.bitsPerChannel)), 5)
         << Pad(to_string(r.payloadBytes), 8)
         << Pad(Fmt(r.fillRatio * 100.0, 2), 8)
         << Pad(Fmt(r.psnr, 2), 8)
         << Pad(Fmt(r.ssim, 4), 9)
         << Pad(Fmt(r.chiSquarePValue, 4), 8)
         << Pad(Fmt(r.rsEstimate, 4), 8)
         << Pad(RiskToString(r.riskLevel), 10)
         << r.timestamp << "\n";
}

RecordStorage::RecordStorage(const string& srcPath, const string& secPath)
    : sourceFile(srcPath), secondFile(secPath) {}

FileHeader RecordStorage::MakeHeader() const {
    FileHeader h = {};
    h.magic[0] = 'S'; h.magic[1] = 'T'; h.magic[2] = 'G'; h.magic[3] = 'R';
    h.version = 1;
    h.recordSize = static_cast<uint32_t>(sizeof(StegoRecord));
    h.reserved = 0;
    return h;
}

void RecordStorage::ReplaceFileAtomic(const string& tempPath, const string& targetPath) const {
    remove(targetPath.c_str());
    if (rename(tempPath.c_str(), targetPath.c_str()) != 0) {
        remove(tempPath.c_str());
        throw runtime_error("Ошибка замены целевого файла: " + targetPath);
    }
}

bool RecordStorage::FileExists(const string& path) const {
    ifstream in(path, ios::binary);
    return in.is_open();
}

void RecordStorage::CreateEmptyFile(const string& path) const {
    CheckSafeDataPath(path);
    string tempPath = path + ".tmp";
    ofstream out(tempPath, ios::binary | ios::trunc);
    if (!out.is_open()) {
        throw runtime_error("Не удалось создать файл: " + path);
    }
    FileHeader h = MakeHeader();
    out.write(reinterpret_cast<const char*>(&h), sizeof(h));
    out.flush();
    bool ok = out.good();
    out.close();
    if (!ok) {
        remove(tempPath.c_str());
        throw runtime_error("Ошибка записи заголовка файла: " + path);
    }
    ReplaceFileAtomic(tempPath, path);
}

int RecordStorage::CountRecords(const string& path) const {
    CheckSafeDataPath(path);
    ifstream in(path, ios::binary | ios::ate);
    if (!in.is_open()) {
        throw runtime_error("Файл не найден или нет доступа: " + path);
    }
    streamoff fileSize = in.tellg();
    if (fileSize < static_cast<streamoff>(sizeof(FileHeader))) {
        throw runtime_error("Нарушен формат файла (малый размер): " + path);
    }

    in.seekg(0, ios::beg);
    FileHeader h = {};
    in.read(reinterpret_cast<char*>(&h), sizeof(h));
    if (!in.good() ||
        h.magic[0] != 'S' || h.magic[1] != 'T' || h.magic[2] != 'G' || h.magic[3] != 'R' ||
        h.version != 1 || h.recordSize != sizeof(StegoRecord)) {
        throw runtime_error("Файл не соответствует формату StegoShield: " + path);
    }

    streamoff dataBytes = fileSize - static_cast<streamoff>(sizeof(FileHeader));
    if (dataBytes % static_cast<streamoff>(sizeof(StegoRecord)) != 0) {
        throw runtime_error("Файл повреждён (размер не кратен размеру записи): " + path);
    }
    return static_cast<int>(dataBytes / static_cast<streamoff>(sizeof(StegoRecord)));
}

bool RecordStorage::ReadRecordAt(const string& path, int index, StegoRecord& outRec) const {
    int total = CountRecords(path);
    if (index < 0 || index >= total) {
        return false;
    }
    ifstream in(path, ios::binary);
    if (!in.is_open()) {
        throw runtime_error("Не удалось открыть файл для чтения: " + path);
    }
    streamoff offset = static_cast<streamoff>(sizeof(FileHeader)) +
                       static_cast<streamoff>(index) * static_cast<streamoff>(sizeof(StegoRecord));
    in.seekg(offset, ios::beg);
    in.read(reinterpret_cast<char*>(&outRec), sizeof(outRec));
    return in.good();
}

int RecordStorage::PrintFile(const string& path) const {
    int total = CountRecords(path);
    if (total == 0) {
        cout << "Файл пуст (записей нет).\n";
        return 0;
    }

    ifstream in(path, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);
    PrintTableHeader();

    // Читаем потоково по одной записи (без массива)
    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        if (!in.good()) {
            throw runtime_error("Ошибка чтения записи из файла.");
        }
        PrintRecordRow(rec);
    }
    cout << "Всего записей: " << total << "\n";
    return total;
}

bool RecordStorage::FindById(uint32_t id, StegoRecord& outRec) const {
    int total = CountRecords(sourceFile);
    ifstream in(sourceFile, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);

    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        if (!in.good()) {
            throw runtime_error("Ошибка чтения файла при поиске.");
        }
        if (rec.id == id) {
            outRec = rec;
            return true;
        }
    }
    return false;
}

uint32_t RecordStorage::NextFreeId() const {
    if (!FileExists(sourceFile)) {
        return 1;
    }
    int total = CountRecords(sourceFile);
    ifstream in(sourceFile, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);

    uint32_t maxId = 0;
    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        if (rec.id > maxId) maxId = rec.id;
    }
    return maxId + 1;
}

void RecordStorage::AddRecord(const StegoRecord& rec) const {
    ValidateRecord(rec);
    if (!FileExists(sourceFile)) {
        CreateEmptyFile(sourceFile);
    }
    StegoRecord tmp = {};
    if (FindById(rec.id, tmp)) {
        throw runtime_error("Запись с ID=" + to_string(rec.id) + " уже существует.");
    }

    ofstream out(sourceFile, ios::binary | ios::in | ios::out | ios::ate);
    if (!out.is_open()) {
        throw runtime_error("Не удалось открыть файл для добавления записи.");
    }
    out.write(reinterpret_cast<const char*>(&rec), sizeof(rec));
    out.flush();
    if (!out.good()) {
        throw runtime_error("Ошибка записи новой записи.");
    }
}

void RecordStorage::UpdateRecord(uint32_t targetId, const StegoRecord& updated) const {
    ValidateRecord(updated);
    if (updated.id != targetId) {
        StegoRecord dup = {};
        if (FindById(updated.id, dup)) {
            throw runtime_error("Новый ID=" + to_string(updated.id) + " уже занят.");
        }
    }

    int total = CountRecords(sourceFile);
    string tempPath = sourceFile + ".tmp";
    ifstream in(sourceFile, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);

    ofstream out(tempPath, ios::binary | ios::trunc);
    if (!out.is_open()) {
        throw runtime_error("Не удалось создать временный файл для изменения.");
    }

    FileHeader h = MakeHeader();
    out.write(reinterpret_cast<const char*>(&h), sizeof(h));

    bool found = false;
    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        if (rec.id == targetId) {
            rec = updated;
            found = true;
        }
        out.write(reinterpret_cast<const char*>(&rec), sizeof(rec));
    }
    out.flush();
    bool ok = out.good();
    in.close();
    out.close();

    if (!ok || !found) {
        remove(tempPath.c_str());
        throw runtime_error(found ? "Ошибка записи при обновлении." : "Запись для изменения не найдена.");
    }
    ReplaceFileAtomic(tempPath, sourceFile);
}

bool RecordStorage::DeleteRecord(uint32_t targetId) const {
    int total = CountRecords(sourceFile);
    string tempPath = sourceFile + ".tmp";
    ifstream in(sourceFile, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);

    ofstream out(tempPath, ios::binary | ios::trunc);
    if (!out.is_open()) {
        throw runtime_error("Не удалось создать временный файл для удаления.");
    }

    FileHeader h = MakeHeader();
    out.write(reinterpret_cast<const char*>(&h), sizeof(h));

    bool deleted = false;
    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        if (rec.id == targetId) {
            deleted = true;
            continue; // Пропускаем удаляемую запись
        }
        out.write(reinterpret_cast<const char*>(&rec), sizeof(rec));
    }
    out.flush();
    bool ok = out.good();
    in.close();
    out.close();

    if (!ok) {
        remove(tempPath.c_str());
        throw runtime_error("Ошибка записи при удалении.");
    }
    ReplaceFileAtomic(tempPath, sourceFile);
    return deleted;
}

int RecordStorage::BuildSecondFile() const {
    int total = CountRecords(sourceFile);
    string tempPath = secondFile + ".tmp";
    ifstream in(sourceFile, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);

    ofstream out(tempPath, ios::binary | ios::trunc);
    if (!out.is_open()) {
        throw runtime_error("Не удалось создать второй бинарный файл.");
    }

    FileHeader h = MakeHeader();
    out.write(reinterpret_cast<const char*>(&h), sizeof(h));

    int count = 0;
    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        if (IsReliableContainer(rec)) {
            out.write(reinterpret_cast<const char*>(&rec), sizeof(rec));
            count++;
        }
    }
    out.flush();
    bool ok = out.good();
    in.close();
    out.close();

    if (!ok) {
        remove(tempPath.c_str());
        throw runtime_error("Ошибка записи второго файла.");
    }
    ReplaceFileAtomic(tempPath, secondFile);
    return count;
}

vector<StegoRecord> RecordStorage::GetSorted(const string& path, int fieldIndex, bool ascending) const {
    int total = CountRecords(path);
    ifstream in(path, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);

    vector<StegoRecord> list;
    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        list.push_back(rec);
    }

    sort(list.begin(), list.end(), [fieldIndex, ascending](const StegoRecord& a, const StegoRecord& b) {
        bool less = false;
        if (fieldIndex == 0) less = a.id < b.id;
        else if (fieldIndex == 1) less = string(a.containerName) < string(b.containerName);
        else if (fieldIndex == 2) less = a.method < b.method;
        else if (fieldIndex == 3) less = a.payloadBytes < b.payloadBytes;
        else if (fieldIndex == 4) less = a.psnr < b.psnr;
        else if (fieldIndex == 5) less = a.ssim < b.ssim;
        else if (fieldIndex == 6) less = a.chiSquarePValue < b.chiSquarePValue;
        else if (fieldIndex == 7) less = a.rsEstimate < b.rsEstimate;
        else less = a.riskLevel < b.riskLevel;
        return ascending ? less : !less;
    });
    return list;
}

vector<StegoRecord> RecordStorage::GetFiltered(const string& path,
                                               bool useMethod, uint8_t method,
                                               bool useMinPsnr, double minPsnr,
                                               bool useMaxRisk, uint8_t maxRisk) const {
    int total = CountRecords(path);
    ifstream in(path, ios::binary);
    in.seekg(sizeof(FileHeader), ios::beg);

    vector<StegoRecord> result;
    StegoRecord rec = {};
    for (int i = 0; i < total; i++) {
        in.read(reinterpret_cast<char*>(&rec), sizeof(rec));
        if (useMethod && rec.method != method) continue;
        if (useMinPsnr && rec.psnr < minPsnr) continue;
        if (useMaxRisk && rec.riskLevel > maxRisk) continue;
        result.push_back(rec);
    }
    return result;
}
