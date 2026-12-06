; Installer der Sprach-App (Inno Setup 6). Wird auf GitHub automatisch gebaut:
;   iscc /DAppVersion=0.2.0 installer\TalkThatTalk.iss
; Erwartet die fertige Ordner-Version in dist\TalkThatTalk-Companion\ (PyInstaller).

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
; Name ist sprachneutral (Windows zeigt ihn unter "Apps" in jeder Sprache gleich)
#define AppName "Talk that Talk Companion"
#define AppExe "TalkThatTalk-Companion.exe"

[Setup]
AppId={{8C7D2F4A-6B1E-4E5C-9A3D-7F2B1C0E5D91}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Yipp und Yapp
; Nur für den eigenen Benutzer -> keine Admin-Rechte nötig.
; Standard-Ordner: C:\Users\<Name>\AppData\Local\Programs\Talk that Talk (im Setup änderbar)
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\Talk that Talk
DisableDirPage=no
DefaultGroupName=Talk that Talk
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=TalkThatTalk-Setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
; Läuft die App noch, bittet das Setup darum, sie zu schließen (gleicher Name wie in ttt_companion.py)
AppMutex=TalkThatTalkCompanion_SingleInstance
CloseApplications=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Sprache automatisch nach Windows-Anzeigesprache (Deutsch, sonst Englisch) – keine Auswahl-Abfrage
ShowLanguageDialog=no
LanguageDetectionMethod=uilanguage

[Languages]
; Englisch zuerst: gilt für alle Systeme, die nicht Deutsch sind
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[CustomMessages]
en.DeleteData=Also delete your settings and the downloaded speech recognition (up to approx. 1.5 GB)?%nIf you choose "No", they are kept for a later reinstall.
de.DeleteData=Auch deine Einstellungen und die heruntergeladene Spracherkennung (bis ca. 1,5 GB) löschen?%nWählst du „Nein“, bleiben sie für eine spätere Neuinstallation erhalten.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\TalkThatTalk-Companion\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Talk that Talk"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\Talk that Talk"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; Autostart-Eintrag (legt die App selbst an) beim Deinstallieren mit entfernen
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "TalkThatTalkCompanion"; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,Talk that Talk}"; Flags: nowait postinstall skipifsilent

[Code]
// Beim Deinstallieren fragen, ob auch Einstellungen und die heruntergeladene Spracherkennung weg sollen.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and not UninstallSilent then
    if MsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO) = IDYES then
    begin
      DelTree(ExpandConstant('{userappdata}\TalkThatTalkCompanion'), True, True, True);
      DelTree(ExpandConstant('{localappdata}\TalkThatTalkCompanion'), True, True, True);
    end;
end;
