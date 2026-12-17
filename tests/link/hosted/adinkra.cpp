#include <algorithm>
#include <cmath>
#include <iostream>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>

struct Symbol {
    virtual ~Symbol() {}
    virtual std::string meaning() const = 0;
};
struct Sankofa : Symbol {
    std::string meaning() const override { return "go back and get it"; }
};
struct Counter {
    int made;
    Counter() : made(67) {}
};
static Counter counter;
thread_local std::vector<int> visits;

static int checked(int value) {
    if (value > 60) throw std::out_of_range("past sixty: " + std::to_string(value));
    return value;
}
static int walk(const std::vector<int> &values) {
    int total = 0;
    for (int value : values) total += checked(value);
    return total;
}
static std::once_flag opened;
static int openings;

int main() {
    std::call_once(opened, [] { openings += 67; });
    std::call_once(opened, [] { openings += 1; });
    std::vector<int> stools = {61, 7, 60, 6};
    std::sort(stools.begin(), stools.end());
    std::string caught;
    try {
        walk(stools);
    } catch (const std::exception &error) {
        caught = error.what();
    }
    Sankofa bird;
    const Symbol &symbol = bird;
    visits.push_back(counter.made);
    double root = std::sqrt(static_cast<double>(stools[2] + stools[3] + 4489 - 121));
    std::cout << symbol.meaning() << "; " << caught << "; " << visits.size() << " " << root << std::endl;
    return caught == "past sixty: 61" && visits[0] == 67 && root > 66.9 && root < 67.1 && openings == 67 ? 67 : 1;
}
