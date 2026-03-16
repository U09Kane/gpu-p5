template <typename T>
__global__ void
kernel_BS (const T* __restrict__ acc_a,
           const T* __restrict__ acc_z,
            size_t* __restrict__ acc_r,
           const size_t zSize,
           const size_t n)
{ 
  size_t i = blockIdx.x*blockDim.x+threadIdx.x;
  if (i >= zSize) return;
  T z = acc_z[i];
  size_t low = 0;
  size_t high = n;
  while (high - low > 1) {
    size_t mid = low + (high - low)/2;
    if (z < acc_a[mid])
      high = mid;
    else
      low = mid;
  }
  acc_r[i] = low;
}

template __global__ void kernel_BS<float>(const float* __restrict__, const float* __restrict__, size_t* __restrict__, const size_t, const size_t);