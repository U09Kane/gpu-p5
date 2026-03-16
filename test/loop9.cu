__global__ void kernel9(int n, int *x, int *y) {
    int idx = threadIdx.x;
    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < idx; ++i) {
            unsigned mask = __ballot_sync(0xFFFFFFFF, (x[idx] + i + j) & 1);
            if (mask & (1u << idx)) {
                y[idx] = x[idx] + j;
            } else {
                y[idx] = x[idx] - j;
            }
        }
    }
}