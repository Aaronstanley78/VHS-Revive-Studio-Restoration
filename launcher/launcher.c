// VHS Revive Studio - portable launcher: starts runtime\pythonw.exe app\main.py
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <wchar.h>
#include <stdlib.h>

static const wchar_t* skip_arg0(const wchar_t* cl) {
    if (*cl == L'"') { cl++; while (*cl && *cl != L'"') cl++; if (*cl) cl++; }
    else { while (*cl && *cl != L' ' && *cl != L'\t') cl++; }
    while (*cl == L' ' || *cl == L'\t') cl++;
    return cl;
}

int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, LPWSTR a, int show) {
    wchar_t dir[MAX_PATH * 2];
    DWORD n = GetModuleFileNameW(NULL, dir, MAX_PATH * 2);
    if (!n) return 1;
    wchar_t* slash = wcsrchr(dir, L'\\');
    if (slash) *slash = 0;
    wchar_t py[MAX_PATH * 2], script[MAX_PATH * 2];
    _snwprintf(py, MAX_PATH * 2, L"%s\\runtime\\pythonw.exe", dir);
    _snwprintf(script, MAX_PATH * 2, L"%s\\app\\main.py", dir);
    if (GetFileAttributesW(py) == INVALID_FILE_ATTRIBUTES) {
        MessageBoxW(NULL, L"The bundled Python runtime is missing (runtime\\pythonw.exe).\nPlease extract the complete archive.",
                    L"VHS Revive Studio", MB_ICONERROR);
        return 2;
    }
    const wchar_t* args = skip_arg0(GetCommandLineW());
    size_t len = wcslen(py) + wcslen(script) + wcslen(args) + 16;
    wchar_t* cmd = (wchar_t*)malloc(len * sizeof(wchar_t));
    _snwprintf(cmd, len, L"\"%s\" \"%s\" %s", py, script, args);
    SetEnvironmentVariableW(L"PYTHONNOUSERSITE", L"1");
    SetEnvironmentVariableW(L"PYTHONHOME", NULL);
    SetEnvironmentVariableW(L"PYTHONPATH", NULL);
    STARTUPINFOW si; PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof(si)); si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxW(NULL, L"Could not start VHS Revive Studio.", L"VHS Revive Studio", MB_ICONERROR);
        free(cmd);
        return 3;
    }
    CloseHandle(pi.hThread); CloseHandle(pi.hProcess);
    free(cmd);
    return 0;
}
