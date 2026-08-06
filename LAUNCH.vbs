
' JARVIS OS — Windowless VBS launcher
' Launches pythonw.exe (no console window)
' Process survives terminal close completely
Set WshShell = CreateObject("WScript.Shell")

' Get folder of this VBS file
sDir = Left(WScript.ScriptFullName, InStrRev(WScript.ScriptFullName, "\"))

' Find pythonw.exe
sPythonW = WshShell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\pythonw.exe"
If Not CreateObject("Scripting.FileSystemObject").FileExists(sPythonW) Then
    sPythonW = "pythonw.exe"  ' try PATH
End If

' Launch JARVIS silently — 0 = no window, False = don't wait
WshShell.Run Chr(34) & sPythonW & Chr(34) & " " & Chr(34) & sDir & "main.py" & Chr(34), 0, False

WScript.Quit
