/* Helper Win32: carrega a DLL Oodle da instalação do jogo e descompacta um bloco. */

typedef void *HANDLE;
typedef void *HMODULE;
typedef unsigned long DWORD;
typedef int BOOL;
typedef unsigned long long SIZE_T;

#define STD_INPUT_HANDLE ((DWORD)-10)
#define GENERIC_READ 0x80000000UL
#define GENERIC_WRITE 0x40000000UL
#define FILE_SHARE_READ 0x00000001UL
#define OPEN_EXISTING 3
#define CREATE_ALWAYS 2
#define FILE_ATTRIBUTE_NORMAL 0x00000080UL
#define MEM_COMMIT 0x00001000UL
#define MEM_RESERVE 0x00002000UL
#define PAGE_READWRITE 0x04UL
#define INVALID_HANDLE_VALUE ((HANDLE)(long long)-1)
#define INVALID_FILE_SIZE 0xFFFFFFFFUL

__declspec(dllimport) HMODULE LoadLibraryA(const char *name);
__declspec(dllimport) void *GetProcAddress(HMODULE module, const char *name);
__declspec(dllimport) HANDLE CreateFileA(
    const char *name, DWORD access, DWORD share, void *security,
    DWORD creation, DWORD flags, HANDLE template_file);
__declspec(dllimport) BOOL ReadFile(HANDLE file, void *buffer, DWORD size, DWORD *read, void *overlapped);
__declspec(dllimport) BOOL WriteFile(HANDLE file, const void *buffer, DWORD size, DWORD *written, void *overlapped);
__declspec(dllimport) DWORD GetFileSize(HANDLE file, DWORD *high);
__declspec(dllimport) BOOL CloseHandle(HANDLE handle);
__declspec(dllimport) void *VirtualAlloc(void *addr, SIZE_T size, DWORD type, DWORD protect);
__declspec(dllimport) BOOL VirtualFree(void *addr, SIZE_T size, DWORD type);
__declspec(dllimport) void ExitProcess(unsigned int code);
__declspec(dllimport) char *GetCommandLineA(void);

typedef long long (*OodleLZ_Decompress_t)(
    const void *src, long long srcLen,
    void *dst, long long dstLen,
    int fuzz, int crc, int verbose,
    void *dstBase, long long dstBaseLen,
    void *cb, void *cbCtx, void *scratch, long long scratchSize,
    int threadPhase);

static long long parse_size(const char *text) {
    long long value = 0;
    while (*text >= '0' && *text <= '9') {
        value = value * 10 + (*text - '0');
        text++;
    }
    return value;
}

static int next_arg(char **cursor, char *out, int out_size) {
    char *p = *cursor;
    int n = 0;
    while (*p == ' ' || *p == '\t') {
        p++;
    }
    if (!*p) {
        return 0;
    }
    if (*p == '"') {
        p++;
        while (*p && *p != '"' && n + 1 < out_size) {
            out[n++] = *p++;
        }
        if (*p == '"') {
            p++;
        }
    } else {
        while (*p && *p != ' ' && *p != '\t' && n + 1 < out_size) {
            out[n++] = *p++;
        }
    }
    out[n] = 0;
    *cursor = p;
    return 1;
}

void mainCRTStartup(void) {
    char dll_path[1024];
    char in_path[1024];
    char out_path[1024];
    char size_text[32];
    char *cmd = GetCommandLineA();
    char dummy[1024];
    HANDLE in_file;
    HANDLE out_file;
    DWORD src_len;
    DWORD read = 0;
    DWORD written = 0;
    long long dst_len;
    long long result;
    void *src;
    void *dst;
    HMODULE dll;
    OodleLZ_Decompress_t decompress;

    if (!next_arg(&cmd, dummy, sizeof(dummy))
        || !next_arg(&cmd, dll_path, sizeof(dll_path))
        || !next_arg(&cmd, in_path, sizeof(in_path))
        || !next_arg(&cmd, out_path, sizeof(out_path))
        || !next_arg(&cmd, size_text, sizeof(size_text))) {
        ExitProcess(1);
    }

    dll = LoadLibraryA(dll_path);
    if (!dll) {
        ExitProcess(2);
    }
    decompress = (OodleLZ_Decompress_t)GetProcAddress(dll, "OodleLZ_Decompress");
    if (!decompress) {
        ExitProcess(3);
    }

    in_file = CreateFileA(in_path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
    if (in_file == INVALID_HANDLE_VALUE) {
        ExitProcess(4);
    }
    src_len = GetFileSize(in_file, 0);
    if (src_len == INVALID_FILE_SIZE) {
        CloseHandle(in_file);
        ExitProcess(4);
    }
    src = VirtualAlloc(0, src_len, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!src || !ReadFile(in_file, src, src_len, &read, 0) || read != src_len) {
        CloseHandle(in_file);
        ExitProcess(4);
    }
    CloseHandle(in_file);

    dst_len = parse_size(size_text);
    dst = VirtualAlloc(0, (SIZE_T)dst_len, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!dst) {
        ExitProcess(5);
    }
    result = decompress(src, src_len, dst, dst_len, 1, 0, 0, 0, 0, 0, 0, 0, 0, 3);
    if (result != dst_len) {
        ExitProcess(6);
    }

    out_file = CreateFileA(out_path, GENERIC_WRITE, 0, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
    if (out_file == INVALID_HANDLE_VALUE
        || !WriteFile(out_file, dst, (DWORD)dst_len, &written, 0)
        || written != (DWORD)dst_len) {
        ExitProcess(7);
    }
    CloseHandle(out_file);
    ExitProcess(0);
}
