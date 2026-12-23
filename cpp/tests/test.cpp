#include "engine.hpp"
#include <gtest/gtest.h>
using namespace qr;
TEST(Tails, Fractional) {
    Vec x(4);
    x << 0, 1, 2, 10;
    auto a = tail(x, .625);
    EXPECT_DOUBLE_EQ(a.first, 2);
    EXPECT_DOUBLE_EQ(a.second, 11. / 1.5);
}
TEST(Tails, Atoms) {
    Vec x(5);
    x << 0, 0, 2, 2, 7;
    EXPECT_DOUBLE_EQ(tail(x, .6).second, 4.5);
    EXPECT_THROW(tail(x, 1.), std::invalid_argument);
}
TEST(Cash, Example) {
    EXPECT_NEAR(expected(Vec::Constant(2, .05), Vec::Constant(2, .4), Vec::Constant(2, 1000)), 40,
                1e-12);
}
TEST(Defaults, SameStreams) {
    Vec t = Vec::Constant(50, -1), r = Vec::Constant(50, .3), c = Vec::Ones(50);
    auto a = simulate(t, r, c, 1000, 31, 1, 25);
    auto b = simulate(t, r, c, 1000, 31, 4, 41);
    EXPECT_EQ(std::get<0>(a), std::get<0>(b));
    EXPECT_EQ(std::get<1>(a), std::get<1>(b));
}
TEST(Defaults, RejectRho) {
    Vec a = Vec::Ones(3);
    EXPECT_THROW(simulate(a, a * 2, a, 5, 1, 1, 1), std::invalid_argument);
}
TEST(Defaults, Frequency) {
    Vec a = Vec::Ones(1);
    auto runs = simulate(a * 0, a * .3, a, 30000, 16, 2, 128);
    EXPECT_NEAR(std::get<0>(runs).mean(), .5, .015);
}
