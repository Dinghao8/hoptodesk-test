@echo off
REM Appium Android test runner for Nox emulator
REM Prerequisites: Nox emulator started. Appium server is embedded:
REM the framework reuses an existing server or launches one automatically.

if not exist venv (
  python -m venv venv
)
call venv\Scripts\activate.bat

python -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

echo [1/3] probe tests (collect page elements)
python -m pytest -m probe
echo [2/3] full tests
python -m pytest
echo [3/3] generate allure report
allure generate reports\allure-results -o reports\allure-report --clean 2>nul
if errorlevel 1 echo [hint] install allure commandline to view the html report
echo done. logs: reports\logs  probe: reports\probe  report: reports\allure-report
