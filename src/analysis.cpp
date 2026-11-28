#include "analysis.h"

#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <vector>

using namespace std;

namespace {

// Вычисление SSIM по яркости Y в неперекрывающихся окнах 8x8 (Wang et al., 2004)
double CalcSsim(const Image& a, const Image& b) {
    int w = a.width;
    int h = a.height;
    size_t nPx = static_cast<size_t>(w) * h;

    vector<double> lumA(nPx), lumB(nPx);
    for (size_t i = 0; i < nPx; i++) {
        lumA[i] = 0.299 * a.pixels[i * 3] + 0.587 * a.pixels[i * 3 + 1] + 0.114 * a.pixels[i * 3 + 2];
        lumB[i] = 0.299 * b.pixels[i * 3] + 0.587 * b.pixels[i * 3 + 1] + 0.114 * b.pixels[i * 3 + 2];
    }

    const double C1 = 6.5025;  // (0.01 * 255)^2
    const double C2 = 58.5225; // (0.03 * 255)^2
    int block = (w >= 8 && h >= 8) ? 8 : min(w, h);

    double sumSsim = 0.0;
    int windows = 0;

    for (int y = 0; y + block <= h; y += block) {
        for (int x = 0; x + block <= w; x += block) {
            int n = block * block;
            double muA = 0.0, muB = 0.0;
            for (int dy = 0; dy < block; dy++) {
                for (int dx = 0; dx < block; dx++) {
                    size_t idx = static_cast<size_t>(y + dy) * w + (x + dx);
                    muA += lumA[idx];
                    muB += lumB[idx];
                }
            }
            muA /= n;
            muB /= n;

            double varA = 0.0, varB = 0.0, covAB = 0.0;
            for (int dy = 0; dy < block; dy++) {
                for (int dx = 0; dx < block; dx++) {
                    size_t idx = static_cast<size_t>(y + dy) * w + (x + dx);
                    double da = lumA[idx] - muA;
                    double db = lumB[idx] - muB;
                    varA += da * da;
                    varB += db * db;
                    covAB += da * db;
                }
            }
            double d = (n > 1) ? static_cast<double>(n - 1) : 1.0;
            varA /= d; varB /= d; covAB /= d;

            double num = (2.0 * muA * muB + C1) * (2.0 * covAB + C2);
            double den = (muA * muA + muB * muB + C1) * (varA + varB + C2);
            sumSsim += (den > 0.0) ? (num / den) : 1.0;
            windows++;
        }
    }
    if (windows == 0) return 1.0;
    double res = sumSsim / windows;
    if (res > 1.0) res = 1.0;
    if (res < -1.0) res = -1.0;
    return res;
}

// Верхняя регуляризованная неполная гамма-функция Q(a, x) для p-value Хи-квадрат
double GammaQ(double a, double x) {
    if (a <= 0.0) return 0.0;
    if (x <= 0.0) return 1.0;
    double gln = lgamma(a);

    if (x < a + 1.0) {
        double ap = a, sum = 1.0 / a, del = sum;
        for (int n = 1; n <= 300; n++) {
            ap += 1.0;
            del *= x / ap;
            sum += del;
            if (fabs(del) < fabs(sum) * 1e-12) break;
        }
        double p = sum * exp(-x + a * log(x) - gln);
        double q = 1.0 - p;
        return q < 0.0 ? 0.0 : (q > 1.0 ? 1.0 : q);
    } else {
        const double FPMIN = 1e-300;
        double b = x + 1.0 - a, c = 1.0 / FPMIN, d = 1.0 / b, h = d;
        for (int i = 1; i <= 300; i++) {
            double an = -static_cast<double>(i) * (i - a);
            b += 2.0;
            d = an * d + b; if (fabs(d) < FPMIN) d = FPMIN;
            c = b + an / c; if (fabs(c) < FPMIN) c = FPMIN;
            d = 1.0 / d;
            double del = d * c;
            h *= del;
            if (fabs(del - 1.0) < 1e-12) break;
        }
        double q = exp(-x + a * log(x) - gln) * h;
        return q < 0.0 ? 0.0 : (q > 1.0 ? 1.0 : q);
    }
}

void ChiSquareWindow(const vector<uint8_t>& px, size_t count, double& outChi2, int& outDf, double& outP) {
    uint64_t hist[256] = {};
    for (size_t i = 0; i < count; i++) {
        hist[px[i]]++;
    }

    double chi2 = 0.0;
    int pairs = 0;
    for (int k = 0; k < 128; k++) {
        double y0 = static_cast<double>(hist[2 * k]);
        double y1 = static_cast<double>(hist[2 * k + 1]);
        double expected = 0.5 * (y0 + y1);
        if (expected >= 5.0) {
            double diff = y0 - expected;
            chi2 += (diff * diff) / expected;
            pairs++;
        }
    }
    outChi2 = chi2;
    outDf = (pairs > 1) ? (pairs - 1) : 1;
    outP = (pairs > 1) ? GammaQ(0.5 * outDf, 0.5 * chi2) : 0.0;
}

int FlipF1(int x) { return x ^ 1; }
int FlipFm1(int x) {
    if (x == 0) return -1;
    if (x == 255) return 256;
    return (x % 2 == 0) ? (x - 1) : (x + 1);
}

int GroupSmoothness(const int g[4]) {
    return abs(g[1] - g[0]) + abs(g[2] - g[1]) + abs(g[3] - g[2]);
}

void CountRsGroups(const Image& img, int ch, bool invertLsb,
                   double& rm, double& sm, double& rmm, double& smm) {
    const int maskPos[4] = {0, 1, 1, 0};
    const int maskNeg[4] = {0, -1, -1, 0};
    long long rPos = 0, sPos = 0, rNeg = 0, sNeg = 0, total = 0;

    for (int y = 0; y < img.height; y++) {
        for (int x = 0; x + 4 <= img.width; x += 4) {
            int g[4], gPos[4], gNeg[4];
            for (int k = 0; k < 4; k++) {
                size_t idx = (static_cast<size_t>(y) * img.width + x + k) * 3u + ch;
                int v = img.pixels[idx];
                if (invertLsb) v = FlipF1(v);
                g[k] = v;
                gPos[k] = (maskPos[k] == 1) ? FlipF1(v) : v;
                gNeg[k] = (maskNeg[k] == -1) ? FlipFm1(v) : v;
            }
            int f0 = GroupSmoothness(g);
            int fP = GroupSmoothness(gPos);
            int fN = GroupSmoothness(gNeg);

            if (fP > f0) rPos++; else if (fP < f0) sPos++;
            if (fN > f0) rNeg++; else if (fN < f0) sNeg++;
            total++;
        }
    }
    if (total == 0) { rm = sm = rmm = smm = 0.0; return; }
    rm = static_cast<double>(rPos) / total;
    sm = static_cast<double>(sPos) / total;
    rmm = static_cast<double>(rNeg) / total;
    smm = static_cast<double>(sNeg) / total;
}

double CalcRsEstimate(const Image& img) {
    if (img.width < 4) return 0.0;
    double sumEst = 0.0;
    int valid = 0;

    for (int ch = 0; ch < 3; ch++) {
        double rm, sm, rmm, smm, rm1, sm1, rmm1, smm1;
        CountRsGroups(img, ch, false, rm, sm, rmm, smm);
        CountRsGroups(img, ch, true, rm1, sm1, rmm1, smm1);

        double d0 = rm - sm, d1 = rm1 - sm1;
        double dm0 = rmm - smm, dm1 = rmm1 - smm1;

        double A = 2.0 * (d1 + d0);
        double B = dm0 - dm1 - d1 - 3.0 * d0;
        double C = d0 - dm0;

        double z = 0.0;
        if (fabs(A) < 1e-12) {
            if (fabs(B) > 1e-12) z = -C / B;
        } else {
            double disc = B * B - 4.0 * A * C;
            if (disc >= 0.0) {
                double z1 = (-B + sqrt(disc)) / (2.0 * A);
                double z2 = (-B - sqrt(disc)) / (2.0 * A);
                z = (fabs(z1) < fabs(z2)) ? z1 : z2;
            }
        }
        if (fabs(z - 0.5) > 1e-9) {
            double p = z / (z - 0.5);
            if (isfinite(p)) {
                if (p < 0.0) p = 0.0;
                if (p > 1.0) p = 1.0;
                sumEst += p;
                valid++;
            }
        }
    }
    return valid > 0 ? (sumEst / valid) : 0.0;
}

} // namespace

QualityResult EvaluateQuality(const Image& original, const Image& stego) {
    if (original.IsEmpty() || stego.IsEmpty() || original.pixels.size() != stego.pixels.size()) {
        throw runtime_error("Невозможно оценить качество: изображения пусты или разного размера.");
    }

    double sumSq = 0.0;
    int maxDiff = 0;
    for (size_t i = 0; i < original.pixels.size(); i++) {
        int d = abs(static_cast<int>(original.pixels[i]) - static_cast<int>(stego.pixels[i]));
        if (d > maxDiff) maxDiff = d;
        sumSq += static_cast<double>(d * d);
    }

    QualityResult q;
    q.maxDiff = maxDiff;
    q.mse = sumSq / static_cast<double>(original.pixels.size());
    q.rmse = sqrt(q.mse);
    if (q.mse <= 1e-12) {
        q.psnr = 100.0;
    } else {
        q.psnr = 10.0 * log10((255.0 * 255.0) / q.mse);
        if (q.psnr > 100.0) q.psnr = 100.0;
    }
    q.ssim = CalcSsim(original, stego);
    return q;
}

AnalysisResult RunSteganalysis(const Image& img) {
    if (img.IsEmpty()) {
        throw runtime_error("Невозможно провести стегоанализ пустого изображения.");
    }

    const double windows[4] = {0.10, 0.25, 0.50, 1.00};
    AnalysisResult res;
    double bestP = -1.0;

    for (int i = 0; i < 4; i++) {
        size_t cnt = static_cast<size_t>(img.pixels.size() * windows[i]);
        if (cnt < 512) cnt = min<size_t>(512, img.pixels.size());
        double chi2 = 0.0, pVal = 0.0;
        int df = 1;
        ChiSquareWindow(img.pixels, cnt, chi2, df, pVal);
        if (pVal > bestP) {
            bestP = pVal;
            res.chiSquareStat = chi2;
            res.chiSquareDf = df;
            res.chiSquarePValue = pVal;
        }
    }

    res.rsEstimate = CalcRsEstimate(img);

    if (res.chiSquarePValue >= 0.90 || res.rsEstimate >= 0.35) {
        res.riskLevel = RISK_HIGH;
        res.verdict = "Высокий риск: обнаружены статистические следы LSB-встраивания.";
    } else if (res.chiSquarePValue >= 0.50 || res.rsEstimate >= 0.15) {
        res.riskLevel = RISK_MEDIUM;
        res.verdict = "Средний риск: заметны умеренные статистические отклонения.";
    } else {
        res.riskLevel = RISK_LOW;
        res.verdict = "Низкий риск: статистические аномалии не превышают порог.";
    }
    return res;
}
