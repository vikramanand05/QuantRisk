#include "engine.hpp"
#include <pybind11/pybind11.h>
#include <pybind11/eigen.h>
#include <pybind11/stl.h>
namespace py = pybind11;
PYBIND11_MODULE(_quant, m) {
    m.def("simulate_portfolio_losses", &qr::simulate,
          "Inputs are normal thresholds, rho, LGD times EAD, count, seed, threads and batch.",
          py::call_guard<py::gil_scoped_release>());
    m.def("shared", &qr::shared);
    m.def("calculate_expected_loss", &qr::expected);
    m.def("calculate_var", [](const qr::Vec &x, double q) { return qr::tail(x, q).first; });
    m.def("calculate_expected_shortfall",
          [](const qr::Vec &x, double q) { return qr::tail(x, q).second; });
    m.def("calculate_risk_metrics", [](const qr::Vec &x, double q) {
        auto pair = qr::tail(x, q);
        py::dict d;
        d["mean"] = x.mean();
        d["ul"] = std::sqrt((x.array() - x.mean()).square().mean());
        d["var"] = pair.first;
        d["es"] = pair.second;
        return d;
    });
}
