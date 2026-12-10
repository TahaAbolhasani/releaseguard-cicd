# Recovery and failure handling

Automatic recovery runs only when `OPERATION_MODE=DEPLOY`, `RECOVERY_READY=true`, `DEPLOYMENT_STARTED=true` and `DEPLOYMENT_VERIFIED` is not true. Before mutation, CD saves the current release identity, historical Compose and verified recovery plan. If the candidate fails verification, CD checks ownership, ensures the prior image is available, revalidates Compose, restores the prior image, and verifies it. A registry pull by digest is available if the local recovery image is absent.

Manual rollback: select `ACTION=ROLLBACK`, enter an earlier successful `TARGET_CD_BUILD_NUMBER`, and leave `CI_BUILD_NUMBER` empty. Current application health is not a prerequisite; the current container must still exist and belong to the expected project. The historical target must pass metadata and image identity checks. Successful manual recovery records both deployment and rollback artifacts. A failed manual restoration does not automatically return to a potentially broken release.

## Six designed scenarios

| Scenario | Started | Verified | Expected behavior |
|---|---|---|---|
| DEPLOY fails before mutation | false | false | Stop, no rollback |
| DEPLOY fails after mutation with recovery ready | true | false | Automatic recovery; original CD remains unsuccessful |
| Manual rollback precheck fails | false | false | PRECHECK_FAILED report when workspace/reporting available |
| Manual rollback fails after mutation | true | false | RESTORE_OR_VERIFY_FAILED; investigate; no automatic reversal |
| Manual rollback succeeds | true | true | CD success; archive deployment and rollback reports |
| Runtime verified, audit fails | true | true | Keep verified runtime; reconcile history; manual mode reports AUDIT_FAILED |

These are designed behaviors, not six independently executed fault-injection tests. If agent, controller or storage fails, recovery/reporting may be unavailable. External data volume persistence is not a backup. Database migrations need compatibility planning and separate recovery procedures.
