@echo off
setlocal
@chcp 65001 >nul
set RELEASE_DIR=dist\kai-mind
set ZIP_FILE=dist\kai-mind.zip

echo 🧹 清除舊的打包資料...
rmdir /s /q %RELEASE_DIR%
del /f /q %ZIP_FILE%
mkdir dist
mkdir %RELEASE_DIR%

echo ✅ 複製 Python 檔案...
xcopy Analysis.py %RELEASE_DIR% /Y
xcopy SmartScoring.py %RELEASE_DIR% /Y
xcopy build_kb.py %RELEASE_DIR% /Y
xcopy query_sqlite.py %RELEASE_DIR% /Y
xcopy gpt_utils.py %RELEASE_DIR% /Y
xcopy gptChat.py %RELEASE_DIR% /Y
xcopy requirements.txt %RELEASE_DIR% /Y
xcopy setup_environment.bat %RELEASE_DIR% /Y
xcopy run_analysis.py %RELEASE_DIR% /Y
xcopy .env %RELEASE_DIR% /Y
xcopy create_release_package.bat %RELEASE_DIR% /Y
xcopy start_application.bat %RELEASE_DIR% /Y


echo ✅ 複製資料夾...
xcopy templates %RELEASE_DIR%\templates /E /I /Y
xcopy static %RELEASE_DIR%\static /E /I /Y
xcopy models %RELEASE_DIR%\models /E /I /Y
xcopy json_data %RELEASE_DIR%\json_data /E /I /Y
xcopy uploads %RELEASE_DIR%\uploads /E /I /Y
xcopy excel_result_Clustered %RELEASE_DIR%\excel_result_Clustered /E /I /Y
xcopy excel_result_Unclustered %RELEASE_DIR%\excel_result_Unclustered /E /I /Y
xcopy chat_history %RELEASE_DIR%\chat_history /E /I /Y
xcopy agents %RELEASE_DIR%\agents /E /I /Y
xcopy utils %RELEASE_DIR%\utils /E /I /Y
xcopy cache %RELEASE_DIR%\cache /E /I /Y
xcopy cluster_excels %RELEASE_DIR%\cluster_excels /E /I /Y
xcopy data %RELEASE_DIR%\data /E /I /Y
xcopy gpt_data %RELEASE_DIR%\gpt_data /E /I /Y
xcopy StorageAddress %RELEASE_DIR%\StorageAddress /E /I /Y
xcopy temp_opened_files %RELEASE_DIR%\temp_opened_files /E /I /Y
xcopy tmp_upload %RELEASE_DIR%\tmp_upload /E /I /Y
xcopy backup %RELEASE_DIR%\backup /E /I /Y

echo 📦 壓縮成 zip...
powershell Compress-Archive -Path "%RELEASE_DIR%" -DestinationPath "%ZIP_FILE%"

echo.
echo ✅ 打包完成！分享 zip 檔案即可：%ZIP_FILE%
pause
