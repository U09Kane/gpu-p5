__global__ void spmv_csr(int* row_ptr, int* col_idx, float* values,
                                 float* x, float* y, int num_rows) {
    int row = blockIdx.x * blockDim.x + threadIdx.x;
    
    if (row < num_rows) {
        float dot = 0.0f;
        int row_start = row_ptr[row];
        int row_end = row_ptr[row + 1];
        
        for (int j = row_start; j < row_end; j++) {
            dot += values[j] * x[col_idx[j]];
        }
        y[row] = dot;
    }
}