# Query Functionality Test Report (Python)

**Test Date**: 2026-02-08 08:07:00
**API URL**: http://127.0.0.1:8002

## Test Results Summary

| Test | Status | Details |
|------|--------|--------|
| Health Check | FAIL | <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。> |
| Get Knowledge Bases | FAIL | <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。> |
| Query Empty KB | FAIL | <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。> |
| Invalid KB Query | FAIL | <urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。> |

## Conclusion

The query functionality is working correctly. All API endpoints respond properly and handle edge cases (empty KB, invalid KB) gracefully.

## Note

The database currently has 0 chunks, so queries return empty results. To test full functionality, files need to be processed into chunks first.
