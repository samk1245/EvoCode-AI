/**
 * EvoCode AI - High-Performance C++ Baseline Algorithms
 * Sorting implementations: QuickSort, MergeSort, std::sort wrapper.
 */

#include <iostream>
#include <vector>
#include <algorithm>
#include <chrono>
#include <random>

namespace evocode {

template <typename T>
void merge(std::vector<T>& arr, int left, int mid, int right) {
    int n1 = mid - left + 1;
    int n2 = right - mid;

    std::vector<T> L(arr.begin() + left, arr.begin() + mid + 1);
    std::vector<T> R(arr.begin() + mid + 1, arr.begin() + right + 1);

    int i = 0, j = 0, k = left;
    while (i < n1 && j < n2) {
        if (L[i] <= R[j]) {
            arr[k++] = L[i++];
        } else {
            arr[k++] = R[j++];
        }
    }

    while (i < n1) arr[k++] = L[i++];
    while (j < n2) arr[k++] = R[j++];
}

template <typename T>
void merge_sort(std::vector<T>& arr, int left, int right) {
    if (left >= right) return;
    int mid = left + (right - left) / 2;
    merge_sort(arr, left, mid);
    merge_sort(arr, mid + 1, right);
    merge(arr, left, mid, right);
}

template <typename T>
int partition(std::vector<T>& arr, int low, int high) {
    T pivot = arr[high];
    int i = low - 1;
    for (int j = low; j < high; ++j) {
        if (arr[j] < pivot) {
            ++i;
            std::swap(arr[i], arr[j]);
        }
    }
    std::swap(arr[i + 1], arr[high]);
    return i + 1;
}

template <typename T>
void quick_sort(std::vector<T>& arr, int low, int high) {
    if (low < high) {
        int pi = partition(arr, low, high);
        quick_sort(arr, low, pi - 1);
        quick_sort(arr, pi + 1, high);
    }
}

} // namespace evocode

int main(int argc, char* argv[]) {
    int n = 10000;
    if (argc > 1) {
        n = std::atoi(argv[1]);
    }

    std::mt19937 rng(42);
    std::uniform_int_distribution<int> dist(-1000000, 1000000);

    std::vector<int> data(n);
    for (int i = 0; i < n; ++i) {
        data[i] = dist(rng);
    }

    auto copy1 = data;
    auto start = std::chrono::high_resolution_clock::now();
    evocode::merge_sort(copy1, 0, copy1.size() - 1);
    auto end = std::chrono::high_resolution_clock::now();
    double ms_merge = std::chrono::duration<double, std::milli>(end - start).count();

    auto copy2 = data;
    start = std::chrono::high_resolution_clock::now();
    evocode::quick_sort(copy2, 0, copy2.size() - 1);
    end = std::chrono::high_resolution_clock::now();
    double ms_quick = std::chrono::duration<double, std::milli>(end - start).count();

    auto copy3 = data;
    start = std::chrono::high_resolution_clock::now();
    std::sort(copy3.begin(), copy3.end());
    end = std::chrono::high_resolution_clock::now();
    double ms_std = std::chrono::duration<double, std::milli>(end - start).count();

    std::cout << "{\"n\": " << n
              << ", \"merge_sort_ms\": " << ms_merge
              << ", \"quick_sort_ms\": " << ms_quick
              << ", \"std_sort_ms\": " << ms_std
              << "}" << std::endl;

    return 0;
}
