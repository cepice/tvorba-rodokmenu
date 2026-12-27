' Spustí sync_and_install.cmd v tomto repu bez okna (pro Plánovač úloh).
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
cmd = fso.BuildPath(scriptDir, "sync_and_install.cmd")
sh.Run "cmd.exe /c """ & cmd & """", 0, False
