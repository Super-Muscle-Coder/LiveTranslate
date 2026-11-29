; ===WCA-CHECKPOINT-START===
; workflow: packaging
; clause: clause_b_engine
; component: cross_cutting
; last_updated_by: coding-agent@2026-11-20#C003
; last_updated_at: 2026-11-20T12:00:00+07:00
;
; EXPERIENCES: []
;
; UNSOLVED_PROBLEMS: []
;
; EVIDENCE: []
;
; NOTES:
;   - content: >
;       Script Inno Setup 7.1.1 cho bộ cài Live Translate (P-002). Cài theo người dùng (không UAC, không HKLM), không hỏi thư mục/thành phần,
;       gói ngôn ngữ đi cùng bộ cài và tự nạp bằng engine.exe import-pack. Mọi giá trị đổi theo lần dựng (phiên bản, đường dẫn, danh sách gói,
;       dung lượng) nằm trong generated.inc do packaging/build_installer.py sinh; không viết cứng giọng hay tên đoạn hiệu chuẩn ở đây.
;       Tham số dòng lệnh thêm: /DataRoot=<thư mục> (cài thử không đụng dữ liệu thật). Gỡ cài đặt: /KEEPDATA giữ dữ liệu không hỏi.
;       Gỡ chỉ xóa {app} và data_root đã ghi lúc cài (kèm tệp đánh dấu .lt_data_root), không xóa theo mẫu rộng.
;       P-002b: /DataRoot không rỗng chỉ nhận khi đã có tệp đánh dấu (thư mục mặc định luôn nhận). Tệp đánh dấu ghi created_by_installer=1
;       (bộ cài tự tạo thư mục mới/rỗng) hoặc =0 (thư mục đã có dữ liệu); cài đè không đổi giá trị. Gỡ chỉ xóa dữ liệu khi =1 (im lặng) hoặc
;       khi người dùng chọn Có (=0, hộp hỏi mặc định Không). Không có tệp đánh dấu: không xóa.
;       Từ P-004 đến P-007 (bản 4.0.x): trình cài chỉ có tiếng Anh ([Languages] en, [Messages] WelcomeLabel2 nêu vi/en/ru), [InstallDelete]
;       xóa đúng lối tắt giấy phép tên tiếng Việt của bản 1.0.0 (có test khóa), danh sách gói (PackList) lấy từ generated.inc (bảy gói).
;       P-014: ảnh logo trình cài (WizardImageFile/WizardSmallImageFile, thư mục wizard\ cạnh .iss); danh sách ngôn ngữ của WelcomeLabel2 sinh từ
;       bộ gói qua generated.inc (WelcomeLanguages), không viết cứng; hai lối tắt app có IconFilename rõ ràng.
;     written_at: 2026-10-31
; ===WCA-CHECKPOINT-END===

#include "generated.inc"

[Setup]
; AppId cố định: bản mới cài đè bản cũ và nhận ra nhau.
AppId={{6D3B1C52-7A41-4E8B-9F0A-2C5E8B71D4A3}
AppName=Live Translate
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}
AppPublisher=Live Translate
DefaultDirName={localappdata}\Programs\LiveTranslate
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutDir}
OutputBaseFilename={#OutName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=no
LanguageDetectionMethod=none
UninstallDisplayName=Live Translate
UninstallDisplayIcon={app}\LiveTranslate.exe
SetupIconFile=livetranslate.ico
; Ảnh logo của trình cài (P-014, D20); nhiều cỡ để Inno chọn theo DPI. Tính từ thư mục chứa .iss; build_installer.py chép wizard\ cạnh .iss.
WizardImageFile=wizard\wizard_large_164x314.bmp,wizard\wizard_large_192x386.bmp,wizard\wizard_large_246x459.bmp,wizard\wizard_large_273x556.bmp,wizard\wizard_large_328x604.bmp,wizard\wizard_large_355x700.bmp,wizard\wizard_large_410x797.bmp
WizardSmallImageFile=wizard\wizard_small_55x55.bmp,wizard\wizard_small_64x68.bmp,wizard\wizard_small_69x69.bmp,wizard\wizard_small_83x80.bmp,wizard\wizard_small_92x97.bmp,wizard\wizard_small_110x106.bmp,wizard\wizard_small_119x123.bmp,wizard\wizard_small_138x140.bmp
CreateUninstallRegKey=yes
SetupLogging=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"

[Messages]
; Chỉ ghi đè lời chào; mọi chuỗi còn lại dùng văn bản tiếng Anh chuẩn của Default.isl.
WelcomeLabel2=[name/ver] shows live subtitles and translates speech entirely on your computer: audio and text are not sent anywhere.%n%n{#WelcomeLanguages} language packs are included; no internet connection is needed, except to install Microsoft Edge WebView2 Runtime if this computer does not have it yet (without it, the app opens in your web browser).

[CustomMessages]
RunApp=Open Live Translate
LicenseShortcut=Live Translate - Licenses
NeedSpace=Drive %1 does not have enough free space: about %2 GB is needed, %3 GB is available. Free up some space and run Setup again. Nothing has been installed.
BadDataRoot=The data folder cannot be used: %1%n%nOnly a new folder, an empty folder, or a folder previously marked by the Live Translate installer is accepted. Nothing has been installed.
PackProgress=Loading language pack %1 (%2/%3): %4
PackFailed=Could not load a language pack: %1%n%nYou can still use Live Translate; open the app to check the pack status and load it again.
WebView2Status=Installing the WebView2 display component...
KeepOrDeleteData=Also delete your settings and language packs?
KeepOrDeletePreexistingData=This data folder existed before Live Translate was installed and may contain your own files. Also delete the settings and language packs in it?%n%nChoosing No keeps everything and is recommended.

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Live Translate"; Filename: "{app}\LiveTranslate.exe"; IconFilename: "{app}\LiveTranslate.exe"; Parameters: "{code:AppParams}"; WorkingDir: "{app}"
Name: "{autoprograms}\{cm:LicenseShortcut}"; Filename: "{app}\THIRD_PARTY_NOTICES.txt"
Name: "{autodesktop}\Live Translate"; Filename: "{app}\LiveTranslate.exe"; IconFilename: "{app}\LiveTranslate.exe"; Parameters: "{code:AppParams}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\LiveTranslate.exe"; Parameters: "{code:AppParams}"; WorkingDir: "{app}"; Description: "{cm:RunApp}"; Flags: nowait postinstall skipifsilent

[InstallDelete]
; Lối tắt giấy phép của bản 1.0.0 (tên tiếng Việt cũ): xóa đúng tệp này khi cài đè.
Type: files; Name: "{autoprograms}\Live Translate - Giấy phép.lnk"

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
const
  PackList = '{#PackList}';
  WebView2ClientKey = '\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';
  DataMarkerName = '.lt_data_root';
  CreatedKey = 'created_by_installer=';
  DataRootFileName = 'data_root.txt';
  KeepDataSwitch = '/KEEPDATA';

var
  NeedDrives: array[0..2] of String;
  NeedMB: array[0..2] of Int64;
  NeedCount: Integer;
  PackErrors: String;
  NewCreatedFlag: String;

// ── data_root ───────────────────────────────────────────────────────────
function DataRoot: String;
begin
  Result := Trim(ExpandConstant('{param:DataRoot|}'));
  if Result = '' then
    Result := ExpandConstant('{localappdata}\LiveTranslate');
  Result := RemoveBackslash(Result);
end;

function IsDefaultDataRoot: Boolean;
begin
  Result := Trim(ExpandConstant('{param:DataRoot|}')) = '';
end;

function AppParams(Param: String): String;
begin
  if IsDefaultDataRoot then
    Result := ''
  else
    Result := '--data-root "' + DataRoot + '"';
end;

// Thư mục cài dự kiến lúc khởi động (chưa có {app}): /DIR nếu có, không thì mặc định của [Setup].
function AppDirGuess: String;
begin
  Result := Trim(ExpandConstant('{param:DIR|}'));
  if Result = '' then
    Result := ExpandConstant('{localappdata}\Programs\LiveTranslate');
  Result := RemoveBackslash(Result);
end;

function PathEquals(const A, B: String): Boolean;
begin
  Result := CompareText(RemoveBackslash(A), RemoveBackslash(B)) = 0;
end;

function HasInstallerMarker(const Dir: String): Boolean;
begin
  Result := FileExists(Dir + '\' + DataMarkerName);
end;

// Giá trị created_by_installer trong tệp đánh dấu: '1' = bộ cài tự tạo thư mục; '0' = thư mục đã có dữ liệu từ trước;
// '' = không có tệp đánh dấu. Tệp đánh dấu cũ (P-002, không có dòng này) và giá trị lạ đều đọc là '0' (không bao giờ xóa).
function MarkerCreatedFlag(const Dir: String): String;
var
  Lines: TArrayOfString;
  I: Integer;
  Line: String;
begin
  Result := '';
  if not HasInstallerMarker(Dir) then Exit;
  Result := '0';
  if LoadStringsFromFile(Dir + '\' + DataMarkerName, Lines) then
    for I := 0 to GetArrayLength(Lines) - 1 do
    begin
      Line := Trim(Lines[I]);
      if Pos(CreatedKey, Line) = 1 then
      begin
        if Trim(Copy(Line, Length(CreatedKey) + 1, 10)) = '1' then Result := '1' else Result := '0';
      end;
    end;
end;

function DirIsEmpty(const Dir: String): Boolean;
var
  FindRec: TFindRec;
begin
  Result := True;
  if FindFirst(Dir + '\*', FindRec) then
  begin
    try
      repeat
        if (FindRec.Name <> '.') and (FindRec.Name <> '..') then Result := False;
      until (Result = False) or (not FindNext(FindRec));
    finally
      FindClose(FindRec);
    end;
  end;
end;

// Thư mục dữ liệu chấp nhận được: tuyệt đối, không phải gốc ổ đĩa/thư mục người dùng/thư mục cài, và
//   mới | rỗng | đã có tệp đánh dấu của bộ cài | là thư mục mặc định (máy từng chạy engine nên có dữ liệu sẵn).
// Thư mục /DataRoot không rỗng mà chưa có tệp đánh dấu bị từ chối dù trông giống dữ liệu Live Translate (packs\, settings.json):
// không ai chứng minh nó là của bộ cài, và gỡ cài đặt có thể xóa nó.
function DataRootIsAcceptable(const Dir: String): Boolean;
begin
  Result := False;
  if (Length(Dir) < 5) or (Dir[2] <> ':') or (Dir[3] <> '\') then Exit;
  if PathEquals(Dir, GetEnv('USERPROFILE')) or PathEquals(Dir, ExpandConstant('{localappdata}')) or
     PathEquals(Dir, AppDirGuess) or PathEquals(Dir, ExpandConstant('{userdocs}')) or
     PathEquals(Dir, ExpandConstant('{userdesktop}')) then Exit;
  if not DirExists(Dir) then begin Result := True; Exit; end;
  if HasInstallerMarker(Dir) then begin Result := True; Exit; end;
  if IsDefaultDataRoot then begin Result := True; Exit; end;
  Result := DirIsEmpty(Dir);
end;

// created_by_installer sẽ ghi cho lần cài này (tính LÚC KHỞI ĐỘNG, trước khi bộ cài đụng vào thư mục):
// thư mục mới hoặc rỗng -> '1'; thư mục đã có dữ liệu -> '0'. Đã có tệp đánh dấu -> giữ nguyên, không ghi lại.
function ComputeCreatedFlag(const Dir: String): String;
begin
  if (not DirExists(Dir)) or DirIsEmpty(Dir) then Result := '1' else Result := '0';
end;

// ── dung lượng ──────────────────────────────────────────────────────────
procedure AddNeed(const Dir: String; Amount: Integer);
var
  Drive: String;
  I: Integer;
begin
  Drive := Uppercase(ExtractFileDrive(Dir));
  for I := 0 to NeedCount - 1 do
    if NeedDrives[I] = Drive then
    begin
      NeedMB[I] := NeedMB[I] + Amount;
      Exit;
    end;
  NeedDrives[NeedCount] := Drive;
  NeedMB[NeedCount] := Amount;
  NeedCount := NeedCount + 1;
end;

function FormatGB(MB: Int64): String;
begin
  Result := Format('%.1f', [MB / 1024.0]);
end;

function EnoughSpace: Boolean;
var
  I: Integer;
  FreeBytes, TotalBytes: Int64;
begin
  Result := True;
  NeedCount := 0;
  AddNeed(AppDirGuess, {#NeedAppMB});
  AddNeed(ExpandConstant('{tmp}'), {#NeedTempMB});
  AddNeed(DataRoot, {#NeedDataMB});
  for I := 0 to NeedCount - 1 do
  begin
    if GetSpaceOnDisk64(NeedDrives[I] + '\', FreeBytes, TotalBytes) then
      if (FreeBytes / (1024.0 * 1024.0)) < NeedMB[I] then
      begin
        SuppressibleMsgBox(FmtMessage(CustomMessage('NeedSpace'), [NeedDrives[I], FormatGB(NeedMB[I]), FormatGB(Round(FreeBytes / (1024.0 * 1024.0)))]),
          mbError, MB_OK, IDOK);
        Log('Not enough space on ' + NeedDrives[I]);
        Result := False;
        Exit;
      end;
  end;
end;

function InitializeSetup: Boolean;
begin
  Result := True;
  if not DataRootIsAcceptable(DataRoot) then
  begin
    SuppressibleMsgBox(FmtMessage(CustomMessage('BadDataRoot'), [DataRoot]), mbError, MB_OK, IDOK);
    Log('Refused data root: ' + DataRoot);
    Result := False;
    Exit;
  end;
  NewCreatedFlag := ComputeCreatedFlag(DataRoot);
  Result := EnoughSpace;
end;

// ── WebView2 ─────────────────────────────────────────────────────────────
function RegPv(RootKey: Integer; const SubKey: String): Boolean;
var
  Version: String;
begin
  Result := RegQueryStringValue(RootKey, SubKey, 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0');
end;

function WebView2Installed: Boolean;
begin
  Result := RegPv(HKLM32, 'SOFTWARE' + WebView2ClientKey) or RegPv(HKLM64, 'SOFTWARE' + WebView2ClientKey) or
            RegPv(HKCU, 'Software' + WebView2ClientKey);
end;

procedure InstallWebView2IfMissing;
var
  Bootstrapper: String;
  ResultCode: Integer;
begin
  if WebView2Installed then
  begin
    Log('WebView2 Runtime found: no bootstrapper run');
    Exit;
  end;
  Bootstrapper := ExpandConstant('{tmp}\MicrosoftEdgeWebview2Setup.exe');
  if not FileExists(Bootstrapper) then
  begin
    Log('WebView2 Runtime missing and no bootstrapper in this setup: the app will open in the browser');
    Exit;
  end;
  WizardForm.StatusLabel.Caption := CustomMessage('WebView2Status');
  WizardForm.FileNameLabel.Caption := '';
  // Cần mạng; thất bại không chặn cài: ứng dụng tự lùi về trình duyệt (E-010).
  if Exec(Bootstrapper, '/silent /install', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
    Log('WebView2 bootstrapper exit code ' + IntToStr(ResultCode))
  else
    Log('WebView2 bootstrapper could not start: ' + SysErrorMessage(ResultCode));
end;

// ── nạp gói ──────────────────────────────────────────────────────────────
function PackAlreadyInstalled(const PackId, Version: String): Boolean;
var
  Raw: AnsiString;
  Text: String;
begin
  Result := False;
  if not LoadStringFromFile(DataRoot + '\packs\' + PackId + '\manifest.json', Raw) then Exit;
  Text := String(Raw);
  StringChangeEx(Text, ' ', '', True);
  StringChangeEx(Text, #13, '', True);
  StringChangeEx(Text, #10, '', True);
  Result := (Pos('"pack_id":"' + PackId + '"', Text) > 0) and (Pos('"version":"' + Version + '"', Text) > 0);
end;

procedure ImportPacks;
var
  Items: TArrayOfString;
  Fields: TArrayOfString;
  I, ResultCode: Integer;
  Params, Archive: String;
begin
  Items := StringSplit(PackList, ['|'], stExcludeEmpty);
  WizardForm.ProgressGauge.Min := 0;
  WizardForm.ProgressGauge.Max := GetArrayLength(Items);
  WizardForm.ProgressGauge.Position := 0;
  for I := 0 to GetArrayLength(Items) - 1 do
  begin
    Fields := StringSplit(Items[I], [';'], stAll);
    Archive := ExpandConstant('{tmp}\packs\') + Fields[0];
    WizardForm.StatusLabel.Caption := FmtMessage(CustomMessage('PackProgress'), [Fields[1], IntToStr(I + 1), IntToStr(GetArrayLength(Items)), Fields[2]]);
    WizardForm.FileNameLabel.Caption := Fields[0];
    if PackAlreadyInstalled(Fields[1], Fields[2]) then
    begin
      Log('Pack ' + Fields[1] + ' ' + Fields[2] + ' already in data root: skipped');
    end
    else
    begin
      Params := '--mode cli ';
      if not IsDefaultDataRoot then
        Params := Params + '--data-root "' + DataRoot + '" ';
      Params := Params + 'import-pack --archive_path "' + Archive + '"';
      if Exec(ExpandConstant('{app}\engine.exe'), Params, ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0) then
        Log('Pack ' + Fields[1] + ' imported')
      else
      begin
        Log('Pack ' + Fields[1] + ' import FAILED, exit code ' + IntToStr(ResultCode));
        PackErrors := PackErrors + Fields[0] + ' (' + IntToStr(ResultCode) + ')' + #13#10;
      end;
    end;
    WizardForm.ProgressGauge.Position := I + 1;
  end;
end;

procedure RecordDataRoot;
begin
  if ForceDirectories(DataRoot) then
  begin
    // Cài đè: tệp đánh dấu đã có thì giữ nguyên giá trị đã ghi lần đầu.
    if not HasInstallerMarker(DataRoot) then
      SaveStringToFile(DataRoot + '\' + DataMarkerName,
        'created by the Live Translate installer' + #13#10 + CreatedKey + NewCreatedFlag + #13#10, False);
    SaveStringsToUTF8File(ExpandConstant('{app}\' + DataRootFileName), [DataRoot], False);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    RecordDataRoot;
    InstallWebView2IfMissing;
    ImportPacks;
    if PackErrors <> '' then
      SuppressibleMsgBox(FmtMessage(CustomMessage('PackFailed'), [PackErrors]), mbError, MB_OK, IDOK);
  end;
end;

// ── gỡ cài đặt ───────────────────────────────────────────────────────────
function UninstallDataRoot: String;
var
  Lines: TArrayOfString;
begin
  Result := ExpandConstant('{localappdata}\LiveTranslate');
  if LoadStringsFromFile(ExpandConstant('{app}\' + DataRootFileName), Lines) and (GetArrayLength(Lines) > 0) and (Trim(Lines[0]) <> '') then
    Result := Trim(Lines[0]);
  Result := RemoveBackslash(Result);
end;

function KeepDataRequested: Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), KeepDataSwitch) = 0 then Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Dir, Flag: String;
  Delete: Boolean;
begin
  if CurUninstallStep = usUninstall then
  begin
    Dir := UninstallDataRoot;
    // Xóa dữ liệu chỉ khi: thư mục có tệp đánh dấu do bộ cài ghi, không phải gốc ổ đĩa/thư mục người dùng.
    if (Length(Dir) < 5) or (Dir[3] <> '\') or PathEquals(Dir, GetEnv('USERPROFILE')) or PathEquals(Dir, ExpandConstant('{localappdata}')) or
       not HasInstallerMarker(Dir) then
    begin
      Log('Data root not removed (missing marker or unsafe path): ' + Dir);
      Exit;
    end;
    Flag := MarkerCreatedFlag(Dir);
    if KeepDataRequested then
      Delete := False
    else if Flag = '1' then
    begin
      // Thư mục do bộ cài tự tạo: gỡ im lặng xóa; có giao diện thì hỏi, mặc định Có.
      if UninstallSilent then
        Delete := True
      else
        Delete := SuppressibleMsgBox(CustomMessage('KeepOrDeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON1, IDYES) = IDYES;
    end
    else
    begin
      // Thư mục đã có dữ liệu từ trước (created_by_installer=0 hoặc tệp đánh dấu cũ): gỡ im lặng KHÔNG xóa; có giao diện thì hỏi, mặc định Không.
      Log('Data root existed before the installer (created_by_installer=' + Flag + ')');
      if UninstallSilent then
        Delete := False
      else
        Delete := SuppressibleMsgBox(CustomMessage('KeepOrDeletePreexistingData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2, IDNO) = IDYES;
    end;
    if Delete then
    begin
      Log('Removing data root ' + Dir);
      if not DelTree(Dir, True, True, True) then
        Log('Some data files could not be removed under ' + Dir);
    end
    else
      Log('Data root kept: ' + Dir);
  end;
end;
