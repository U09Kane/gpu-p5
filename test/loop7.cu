__global__ void kernel7(int n, int *x, int *y) {
    int idx = threadIdx.x;
    bool outer = (idx & 1) == 0;
    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < idx; ++i) {
            if (outer) {
                if ((i & idx) != 0) {
                    y[idx] = x[idx] + i;
                } else {
                    y[idx] = x[idx] - i;
                }
            } else {
                y[idx] = x[idx] * j;
            }
        }
    }
}