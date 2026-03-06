@echo off
echo ============================================
echo   POTHOLE DETECTION PIPELINE MONITOR
echo ============================================
echo.

REM Get the latest execution
echo [1/5] Fetching latest execution...
aws stepfunctions list-executions --state-machine-arn arn:aws:states:ap-south-1:258049577439:stateMachine:pothole-pipeline-dev --region ap-south-1 --max-results 1 --query "executions[0].[name,status,startDate]" --output table

echo.
echo [2/5] Checking execution status...
for /f "tokens=*" %%a in ('aws stepfunctions list-executions --state-machine-arn arn:aws:states:ap-south-1:258049577439:stateMachine:pothole-pipeline-dev --region ap-south-1 --max-results 1 --query "executions[0].executionArn" --output text') do set EXEC_ARN=%%a

if "%EXEC_ARN%"=="None" (
    echo No executions found. Upload a video first.
    goto :end
)

echo Execution ARN: %EXEC_ARN%
echo.

echo [3/5] Getting execution details...
aws stepfunctions describe-execution --execution-arn %EXEC_ARN% --region ap-south-1 --query "{Status:status,StartTime:startDate,StopTime:stopDate}" --output table

echo.
echo [4/5] Checking S3 for processed files...
echo.
echo --- Uploaded Videos ---
aws s3 ls s3://pothole-detection-dev-258049577439/uploads/raw/ --recursive --region ap-south-1

echo.
echo --- Extracted Frames ---
aws s3 ls s3://pothole-detection-dev-258049577439/processing/ --recursive --region ap-south-1 2>nul || echo No frames yet

echo.
echo --- Generated Complaints ---
aws s3 ls s3://pothole-detection-dev-258049577439/complaints/ --recursive --region ap-south-1 2>nul || echo No complaints yet

echo.
echo [5/5] Checking DynamoDB records...
aws dynamodb scan --table-name pothole-detection-dev --region ap-south-1 --select COUNT --query "Count" --output text
echo records found in DynamoDB

:end
echo.
echo ============================================
echo   Monitor complete!
echo ============================================
pause
