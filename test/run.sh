for A in loop6 loop7 loop8 loop9 loop10
do
    nvcc -cubin -arch=sm_52 $A.cu -o $A.cubin && \
    cuobjdump --dump-sass $A.cubin > $A.sass && \
    rm $A.cubin
done

