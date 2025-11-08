#define _X86_

#include <iostream>
#include <windows.h>

// Forward declaration of the function from DLL
extern "C" __declspec(dllimport) int NIGS_1();

int main() {
  HMODULE hnm;
  hnm = GetModuleHandle("NeoMon.dll");
  if (!hnm) {
    std::cout << "Failed to acquire NeoMon handle\n";
    return 1;
  }
  std::cout << "Found NeoMon.dll at " << std::hex << hnm << std::endl;

  int a = NIGS_1();
  std::cout << "Function NIGS_1 called successfully: " << std::hex << a
            << std::endl;

  size_t M = 10;
  for (size_t i = 0; i < M; ++i)
    Sleep(100);

  std::cout << "Wait ended successfully!" << std::endl;

  return 0;
}