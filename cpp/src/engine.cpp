#include "engine.hpp"
#include <random>
#include <algorithm>
#include <cmath>
#include <stdexcept>
namespace qr {
static void check(const Vec &t, const Vec &rho, const Vec &cost) {
    if (!t.size() || t.size() != rho.size() || t.size() != cost.size() || t.hasNaN() ||
        !rho.allFinite() || rho.minCoeff() < 0 || rho.maxCoeff() > 1 || !cost.allFinite() ||
        cost.minCoeff() < 0)
        throw std::invalid_argument("invalid portfolio");
}
double expected(const Vec &p, const Vec &lgd, const Vec &ead) {
    check(p, lgd, ead);
    if (!p.allFinite() || p.minCoeff() < 0 || p.maxCoeff() > 1)
        throw std::invalid_argument("invalid PD");
    return (p.array() * lgd.array() * ead.array()).sum();
}
static std::uint64_t mix(std::uint64_t x) {
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
Outputs simulate(const Vec &t, const Vec &rho, const Vec &cost, int n, std::uint64_t seed,
                 int threads, int batch) {
    check(t, rho, cost);
    if (n <= 0 || threads <= 0 || threads > 128 || batch <= 0)
        throw std::invalid_argument("bad simulation size");
    Vec a = rho.array().sqrt(), b = (1. - rho.array()).sqrt();
    Vec loss(n), factor(n);
    Counts count(n);
    const int blocks = 1 + (n - 1) / batch;
#pragma omp parallel for num_threads(threads) schedule(static)
    for (int block = 0; block < blocks; ++block) {
        const int start = block * batch;
        const int stop = start + std::min(n - start, batch);
        for (int j = start; j < stop; ++j) {
            std::mt19937_64 rng(mix(seed + 0x9e3779b97f4a7c15ULL * (j + 1ULL)));
            std::normal_distribution<double> normal;
            const double m = normal(rng);
            double sum = 0;
            int hits = 0;
            for (Eigen::Index i = 0; i < t.size(); ++i) {
                if (a[i] * m + b[i] * normal(rng) < t[i]) {
                    sum += cost[i];
                    ++hits;
                }
            }
            loss[j] = sum;
            count[j] = hits;
            factor[j] = m;
        }
    }
    return {std::move(loss), std::move(count), std::move(factor)};
}
Vec shared(const Vec &t, const Vec &rho, const Vec &cost, const Vec &m, const Eigen::MatrixXd &e) {
    check(t, rho, cost);
    if (m.size() != e.rows() || t.size() != e.cols() || !m.allFinite() || !e.allFinite())
        throw std::invalid_argument("shocks");
    Vec v = Vec::Zero(m.size());
    for (Eigen::Index i = 0; i < t.size(); ++i)
        for (Eigen::Index j = 0; j < m.size(); ++j)
            if (std::sqrt(rho[i]) * m[j] + std::sqrt(1 - rho[i]) * e(j, i) < t[i])
                v[j] += cost[i];
    return v;
}
std::pair<double, double> tail(Vec x, double q) {
    if (!x.size() || !x.allFinite() || !(q > 0 && q < 1))
        throw std::invalid_argument("sample or alpha");
    std::sort(x.data(), x.data() + x.size());
    const double pos = q * x.size();
    const auto k = static_cast<Eigen::Index>(std::ceil(pos)) - 1;
    const double var = x[k];
    return {var, var + (x.array() - var).max(0.).sum() / ((1 - q) * x.size())};
}
} // namespace qr
