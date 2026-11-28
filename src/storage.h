#pragma once

#include "record.h"

#include <string>
#include <vector>

// Заголовок бинарного файла записей (16 байт)
struct FileHeader {
    char magic[4];       // "STGR"
    uint32_t version;    // 1
    uint32_t recordSize; // sizeof(StegoRecord)
    uint32_t reserved;   // 0
};

// Класс потоковой работы с бинарными файлами записей
// Добавление, изменение, удаление и поиск выполняются БЕЗ вспомогательного массива (п. 4.2.4–4.2.5 ТЗ)
class RecordStorage {
private:
    std::string sourceFile;
    std::string secondFile;

    FileHeader MakeHeader() const;
    void ReplaceFileAtomic(const std::string& tempPath, const std::string& targetPath) const;

public:
    RecordStorage(const std::string& srcPath, const std::string& secPath);

    std::string GetSourcePath() const { return sourceFile; }
    std::string GetSecondPath() const { return secondFile; }

    bool FileExists(const std::string& path) const;
    void CreateEmptyFile(const std::string& path) const;
    int CountRecords(const std::string& path) const;

    // Потоковые операции без вспомогательного массива:
    bool ReadRecordAt(const std::string& path, int index, StegoRecord& outRec) const;
    int PrintFile(const std::string& path) const;
    bool FindById(uint32_t id, StegoRecord& outRec) const;
    uint32_t NextFreeId() const;
    void AddRecord(const StegoRecord& rec) const;
    void UpdateRecord(uint32_t targetId, const StegoRecord& updated) const;
    bool DeleteRecord(uint32_t targetId) const;
    int BuildSecondFile() const;

    // Операции сортировки и фильтрации с использованием контейнера std::vector (п. 4.2.7, 4.3.4 ТЗ):
    std::vector<StegoRecord> GetSorted(const std::string& path, int fieldIndex, bool ascending) const;
    std::vector<StegoRecord> GetFiltered(const std::string& path,
                                         bool useMethod, uint8_t method,
                                         bool useMinPsnr, double minPsnr,
                                         bool useMaxRisk, uint8_t maxRisk) const;
};

// Печать заголовка и одной строки таблицы в консоль
void PrintTableHeader();
void PrintRecordRow(const StegoRecord& r);
