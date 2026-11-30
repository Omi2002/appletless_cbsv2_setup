@echo off
color a
SET JAR_FILE=ClientSideApplication.jar
SET PROPS_FILE=ClientSystemUrl.properties
SET JAVA_OPTS=-Xmx512M
java %JAVA_OPTS% -jar "%~dp0%JAR_FILE%" "%~dp0%PROPS_FILE%"

echo  This batch file close after 60 seconds
timeout /t 1
echo Closing now...
exit