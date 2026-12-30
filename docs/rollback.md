# Rollback to a previous approved version
1. Find the last good version in Model Registry (status Approved).
2. GitHub, Actions, "Deploy model", Run workflow: action=deploy, version=VERSION_NUMBER.
3. Verify: the run ends InService with a config named loan-triage-vVERSION_NUMBER-..., and
   invoke.py returns probabilities for the two test accounts.
4. Mark the bad version Rejected so "latest approved" cannot redeploy it.

A live rollback has not been performed.
