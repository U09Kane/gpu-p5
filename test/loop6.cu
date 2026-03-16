__global__ void kernel6(int n, int *x, int *y) {
    int idx = threadIdx.x;
    for (int j = 0; j < n; ++j) {
        if (x[idx] > n/2) {
            for (int i = 0; i < idx; ++i) {
                y[idx] += x[idx] * 2;
            }
        } else {
            y[idx] = x[idx] + 1;
        }
    }
}