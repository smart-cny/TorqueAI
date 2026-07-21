@echo off
setlocal
set GRADLE_VERSION=8.9
set BASE_DIR=%USERPROFILE%\.gradle\custom-wrapper
set DIST_DIR=%BASE_DIR%\gradle-%GRADLE_VERSION%
set ZIP=%BASE_DIR%\gradle-%GRADLE_VERSION%-bin.zip
if not exist "%DIST_DIR%\bin\gradle.bat" (
  if not exist "%BASE_DIR%" mkdir "%BASE_DIR%"
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ProgressPreference='SilentlyContinue'; Invoke-WebRequest 'https://services.gradle.org/distributions/gradle-%GRADLE_VERSION%-bin.zip' -OutFile '%ZIP%'; Expand-Archive -Force '%ZIP%' '%BASE_DIR%'"
)
call "%DIST_DIR%\bin\gradle.bat" %*
endlocal
