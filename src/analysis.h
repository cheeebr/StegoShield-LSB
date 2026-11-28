#pragma once

#include "stego.h"

#include <string>

// Метрики визуального качества
struct QualityResult {
    double mse = 0.0;
    double rmse = 0.0;
    double psnr = 100.0;
    double ssim = 1.0;
    int maxDiff = 0;
};

// Метрики статистического стегоанализа (обнаруживаемость)
struct AnalysisResult {
    double chiSquareStat = 0.0;
    int chiSquareDf = 1;
    double chiSquarePValue = 0.0; // p-value Хи-квадрат атаки Вестфельда–Пфитцмана
    double rsEstimate = 0.0;      // Оценка заполнения по RS-анализу Фридрих [0..1]
    uint8_t riskLevel = RISK_LOW;
    std::string verdict;
};

// Оценка визуального качества (MSE, RMSE, PSNR, SSIM)
QualityResult EvaluateQuality(const Image& original, const Image& stego);

// Стегоанализ изображения (Хи-квадрат и RS-анализ)
AnalysisResult RunSteganalysis(const Image& img);
