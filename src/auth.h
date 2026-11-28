#pragma once

#include <cstdint>
#include <string>
#include <vector>

// Вычисление криптографического хеша SHA-256 (32 байта)
std::vector<uint8_t> ComputeSha256(const std::vector<uint8_t>& data);
std::vector<uint8_t> ComputeSha256Text(const std::string& text);
std::string BytesToHex(const std::vector<uint8_t>& bytes);

// Класс управления учётными данными (хранит соль и хеш пароля, без открытого пароля)
class AuthManager {
private:
    std::string authFile;

    struct AuthRecord {
        char magic[4];          // Сигнатура "STGA"
        uint32_t version;       // Версия формата = 1
        uint32_t iterations;    // Число раундов хеширования = 10000
        char username[64];      // Логин
        uint8_t salt[16];       // Случайная соль (16 байт)
        uint8_t hash[32];       // Итерированный SHA-256
    };

    std::vector<uint8_t> HashPassword(const std::string& password, const uint8_t salt[16], uint32_t iterations) const;

public:
    AuthManager(const std::string& filePath);

    bool HasCredentials() const;
    void SetupCredentials(const std::string& username, const std::string& password);
    bool VerifyCredentials(const std::string& username, const std::string& password) const;
};

// Скрытый ввод пароля в терминале (POSIX termios на Linux)
std::string ReadPasswordHidden(const std::string& prompt);
