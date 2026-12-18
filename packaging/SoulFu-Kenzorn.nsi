Unicode true
!include "MUI2.nsh"

Name "SoulFu: Kenzorn"
OutFile "../source-tree/dist/SoulFu-Kenzorn-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\SoulFu Kenzorn"
InstallDirRegKey HKCU "Software\SoulFuKenzorn" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ShowInstDetails show
ShowUnInstDetails show

!define PRODUCT_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "PortugueseBR"

VIProductVersion "0.1.0.0"
VIAddVersionKey "ProductName" "SoulFu: Kenzorn"
VIAddVersionKey "FileDescription" "Instalador do SoulFu: Kenzorn"
VIAddVersionKey "CompanyName" "Kenzorn"
VIAddVersionKey "FileVersion" "0.1.0"

Section "Jogo" SEC_GAME
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File "../source-tree/dist/soulfu.exe"
  File "../source-tree/dist/datafile.sdf"
  File "../source-tree/dist/Manual.htm"
  File "../source-tree/dist/soulfu.jpg"
  File "../source-tree/dist/Chest.ico"
  File "../source-tree/dist/SDL2.dll"
  File "../source-tree/dist/SDL2_net.dll"

  WriteRegStr HKCU "Software\SoulFuKenzorn" "InstallDir" "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"

  CreateDirectory "$SMPROGRAMS\SoulFu Kenzorn"
  CreateShortCut "$SMPROGRAMS\SoulFu Kenzorn\SoulFu - Kenzorn.lnk" "$INSTDIR\soulfu.exe" "" "$INSTDIR\Chest.ico"
  CreateShortCut "$SMPROGRAMS\SoulFu Kenzorn\Desinstalar.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\SoulFu - Kenzorn.lnk" "$INSTDIR\soulfu.exe" "" "$INSTDIR\Chest.ico"

  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn" "DisplayName" "SoulFu: Kenzorn"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn" "DisplayVersion" "0.1.0"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn" "Publisher" "Kenzorn"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  Delete "$DESKTOP\SoulFu - Kenzorn.lnk"
  Delete "$SMPROGRAMS\SoulFu Kenzorn\SoulFu - Kenzorn.lnk"
  Delete "$SMPROGRAMS\SoulFu Kenzorn\Desinstalar.lnk"
  RMDir "$SMPROGRAMS\SoulFu Kenzorn"

  Delete "$INSTDIR\soulfu.exe"
  Delete "$INSTDIR\datafile.sdf"
  Delete "$INSTDIR\Manual.htm"
  Delete "$INSTDIR\soulfu.jpg"
  Delete "$INSTDIR\Chest.ico"
  Delete "$INSTDIR\SDL2.dll"
  Delete "$INSTDIR\SDL2_net.dll"
  Delete "$INSTDIR\Uninstall.exe"

  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SoulFuKenzorn"
  DeleteRegKey HKCU "Software\SoulFuKenzorn"

  ; Deliberately do not recursively delete $INSTDIR: save/config files are user data.
  RMDir "$INSTDIR"
SectionEnd
