@echo off
echo ============================================
echo   Terminal Corrupta - Generando .exe
echo ============================================

:: Instalar dependencias si no están
pip install pygame pyinstaller --quiet

:: Entrar a la carpeta ascii si existe
if exist "ascii\" (
    cd ascii
)

:: Compilar
pyinstaller terminal_corrupta.spec --clean

echo.
if exist "dist\TerminalCorrupta.exe" (
    echo  EXE generado: dist\TerminalCorrupta.exe
    explorer dist
) else (
    echo  ERROR: no se genero el exe. Revisa los mensajes arriba.
)
pause
