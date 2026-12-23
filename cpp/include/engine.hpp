#pragma once
#include <Eigen/Core>
#include <cstdint>
#include <tuple>
namespace qr {
using Vec = Eigen::VectorXd;
using Counts = Eigen::VectorXi;
using Outputs = std::tuple<Vec, Counts, Vec>;
Outputs simulate(const Vec &, const Vec &, const Vec &, int, std::uint64_t, int, int);
double expected(const Vec &, const Vec &, const Vec &);
std::pair<double, double> tail(Vec, double);
Vec shared(const Vec &, const Vec &, const Vec &, const Vec &, const Eigen::MatrixXd &);
} // namespace qr
