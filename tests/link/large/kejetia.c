#include <llvm-c/Analysis.h>
#include <llvm-c/Core.h>
#include <llvm-c/IRReader.h>
#include <llvm-c/Target.h>
#include <llvm-c/TargetMachine.h>
#include <llvm-c/Transforms/PassBuilder.h>
#include <stdio.h>
#include <string.h>

static const char source[] =
    "define i32 @kejetia(i32 %stalls, i32 %traders) {\n"
    "entry:\n"
    "  %sum = add i32 %stalls, %traders\n"
    "  %twice = mul i32 %sum, 2\n"
    "  %half = sdiv i32 %twice, 2\n"
    "  ret i32 %half\n"
    "}\n";

int main(void) {
    LLVMInitializeAllTargetInfos();
    LLVMInitializeAllTargets();
    LLVMInitializeAllTargetMCs();
    LLVMInitializeAllAsmPrinters();
    LLVMInitializeAllAsmParsers();
    int targets = 0;
    unsigned long long bytes = 0;
    for (LLVMTargetRef target = LLVMGetFirstTarget(); target; target = LLVMGetNextTarget(target)) {
        if (!LLVMTargetHasTargetMachine(target) || !LLVMTargetHasAsmBackend(target)) continue;
        const char *name = LLVMGetTargetName(target);
        const char *triple = !strcmp(name, "aarch64") ? "aarch64-unknown-linux-gnu"
                           : !strcmp(name, "x86-64") ? "x86_64-unknown-linux-gnu"
                           : !strcmp(name, "riscv64") ? "riscv64-unknown-linux-gnu"
                           : !strcmp(name, "ppc64le") ? "powerpc64le-unknown-linux-gnu"
                           : !strcmp(name, "systemz") ? "s390x-unknown-linux-gnu"
                           : !strcmp(name, "arm") ? "armv7-unknown-linux-gnueabihf"
                           : !strcmp(name, "mips64el") ? "mips64el-unknown-linux-gnuabi64"
                           : !strcmp(name, "loongarch64") ? "loongarch64-unknown-linux-gnu" : 0;
        if (!triple) continue;
        LLVMContextRef context = LLVMContextCreate();
        LLVMMemoryBufferRef text = LLVMCreateMemoryBufferWithMemoryRangeCopy(source, sizeof source - 1, "kejetia");
        LLVMModuleRef module = 0;
        char *message = 0;
        if (LLVMParseIRInContext(context, text, &module, &message)) { fprintf(stderr, "parse: %s\n", message); return 1; }
        LLVMSetTarget(module, triple);
        LLVMTargetMachineRef machine = LLVMCreateTargetMachine(target, triple, "", "", LLVMCodeGenLevelDefault,
                                                               LLVMRelocPIC, LLVMCodeModelDefault);
        if (!machine) { fprintf(stderr, "no machine for %s\n", triple); return 1; }
        LLVMPassBuilderOptionsRef options = LLVMCreatePassBuilderOptions();
        LLVMErrorRef failed = LLVMRunPasses(module, "default<O2>", machine, options);
        if (failed) { fprintf(stderr, "passes failed for %s\n", triple); return 1; }
        LLVMDisposePassBuilderOptions(options);
        LLVMMemoryBufferRef object = 0;
        if (LLVMTargetMachineEmitToMemoryBuffer(machine, module, LLVMObjectFile, &message, &object)) {
            fprintf(stderr, "emit %s: %s\n", triple, message);
            return 1;
        }
        bytes += LLVMGetBufferSize(object);
        targets++;
        LLVMDisposeMemoryBuffer(object);
        LLVMDisposeTargetMachine(machine);
        LLVMDisposeModule(module);
        LLVMContextDispose(context);
    }
    printf("kejetia: %d targets, %llu object bytes\n", targets, bytes);
    return targets >= 2 && bytes > 0 ? 67 : 1;
}
