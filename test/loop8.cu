__global__ void kernel8(int n, int *x, int *y) {
    int idx = threadIdx.x;
    int key = idx & 3;
    for (int j = 0; j < n; ++j) {
        for (int i = 0; i < idx; ++i) {
            switch (key) {
                case 0:
                    y[idx] = x[idx] + 100;
                    break;
                case 1:
                case 2:
                    y[idx] = x[idx] * 2;
                case 3:
                    y[idx] -= 5;
                    break;
                default:
                    y[idx] = 0;
            }
        }
    }
}