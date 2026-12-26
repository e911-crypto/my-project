import sys, os
import buildings as b
b.REG["rmu_shop"] = ("bld_shop", "rmu_shop", [("", (0, 4.5, -2), (22, 11, -34))])
b.REG["store_in"] = ("bld_store", "store_in", [("", (0, 3, -3), (20, 9, -32))])
b.OUT = "/tmp/claude-0/s/718508550657/scratchpad/m48/rmu/rmu48/bld"; b.run(sys.argv[1])
