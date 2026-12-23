@echo off
rem  Loads the game program (work\disc\SLPM_658.67) into a Ghidra project out\ghidra\gos2.gpr
rem  and analyses it (portable Ghidra 12.1.4 + Java 21 + Emotion Engine add-on in devtools\).
rem  $gp = 0x1A2770 (from .reginfo). Console only, no windows.
setlocal
cd /d "%~dp0..\.."
for /d %%J in ("D:\claude\Headhunter\headhunter-enhanced\devtools\jdk-21*") do set "JAVA_HOME=%%J"
set "GHIDRA=D:\claude\Headhunter\headhunter-enhanced\devtools\ghidra_12.1.4_PUBLIC"
set "PROGRAM=%CD%\work\disc\SLPM_658.67"
if not exist "out\ghidra" mkdir "out\ghidra"
call "%GHIDRA%\support\analyzeHeadless.bat" "%CD%\out\ghidra" gos2 ^
    -import "%PROGRAM%" -overwrite -processor r5900:LE:32:default ^
    -scriptPath "%CD%\tools\re\ghidra" -preScript SetGp.java 0x1A2770 ^
    -postScript ProgramStats.java -log "%CD%\out\ghidra\import.log" || exit /b 1
exit /b 0
