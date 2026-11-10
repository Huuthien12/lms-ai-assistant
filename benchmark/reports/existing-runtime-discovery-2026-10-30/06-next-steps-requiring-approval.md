# Exact next steps requiring operator approval

The current session is not authorized to run these commands. They are provided for the operator after confirming the targets are isolated.

## Read-only operator status checks

```powershell
Get-Service MSSQLSERVER,MySQL80
Get-NetTCPConnection -State Listen | Where-Object LocalPort -in 1433,3306,8088
```

## Required operator attestations before any startup

- State the isolated SQL database name and confirm FastAPI may run schema initialization there.
- State the isolated Moodle URL/port and confirm its data is non-production.
- Identify test Student A, Student B, and optional sync-capable teacher accounts plus their allowed test courses; do not send tokens/passwords in chat.
- Approve the specific FastAPI and Streamlit launch procedure in the prior live-UI preflight runbook.

Only then may an operator-approved launch occur. This discovery task does not authorize it.
