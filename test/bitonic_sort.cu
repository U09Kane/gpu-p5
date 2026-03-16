__global__ void bitonicSortGlobal(int* arr, int j, int k) {
    unsigned int i, ij;

    i = threadIdx.x + blockDim.x * blockIdx.x;
    ij = i ^ j;
    if (ij > i) {
        if ((i & k) == 0) {
            if (arr[i] > arr[ij]) {
                int temp = arr[i];
                arr[i] = arr[ij];
                arr[ij] = temp;
            }
        } else {
            if (arr[i] < arr[ij]) {
                int temp = arr[i];
                arr[i] = arr[ij];
                arr[ij] = temp;
            }
        }
    }
}
