ASCEND_HOME_PATH	    ?= /usr/local/Ascend/ascend-toolkit/latest

COMPILER                    := ${ASCEND_HOME_PATH}/compiler/ccec_compiler/bin/ccec
HOST_COMPILER               := g++
COMPILER_FLAG               := -xcce -O2 -std=c++17 --cce-enable-sanitizer -g
HOST_COMPILER_FLAG          := -O2 -std=c++17
LINK_FLAG                   := --cce-fatobj-link --cce-enable-sanitizer
DAV_FLAG                    := --cce-aicore-arch=dav-c220-vec
ASCENDC_INC_FLAG            := -I${ASCEND_HOME_PATH}/compiler/tikcpp/tikcfw -I${ASCEND_HOME_PATH}/compiler/tikcpp/tikcfw/impl -I${ASCEND_HOME_PATH}/compiler/tikcpp/tikcfw/interface -I${ASCEND_HOME_PATH}/include # 参考device_intf.cmake的配置简化
HOST_INC_FLAG               := -I${ASCEND_HOME_PATH}/include -I${ASCEND_HOME_PATH}/tools/mssanitizer/include/acl
LINK_LIBS                   := -L${ASCEND_HOME_PATH}/lib64 -lruntime -lascendcl -lstdc++
LINK_LIBS                   += -L${ASCEND_HOME_PATH}/tools/mssanitizer/lib64 -lascend_acl_hook

all: build

build: memory_unused_kernel.o main.o memory_unused.fatbin

memory_unused_kernel.o: memory_unused_kernel.cpp
	$(COMPILER) $(COMPILER_FLAG) $(DAV_FLAG) $(ASCENDC_INC_FLAG) -o $@ -c $^

main.o: main.cpp
	$(HOST_COMPILER) $(HOST_COMPILER_FLAG) $(HOST_INC_FLAG) -o $@ -c $^

memory_unused.fatbin: memory_unused_kernel.o main.o
	$(COMPILER) $(LINK_FLAG) $(DAV_FLAG) -o $@ $^ ${LINK_LIBS}

.PHONY: clean
clean:
	rm *.o memory_unused.fatbin
