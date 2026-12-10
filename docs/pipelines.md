# Pipeline stages

## CI

| Stage | Responsibility |
|---|---|
| Checkout | Retrieve source from SCM |
| Environment Check | Verify Python and Git |
| Install Dependencies | Prepare Python virtual environment |
| Version Metadata | Capture version and Git commit |
| Test | Run Pytest and archive JUnit output |
| Stash Tested Source | Transfer exact tested files to build agent |
| Build Docker Image | Build and label image with CI number, version and commit |
| Container Smoke Test | Run exact image and check health/version; clean temporary container |
| Publish Docker Image | Push tags and verify registry digest |
| Generate Release Metadata | Archive manifest; successful CI triggers CD asynchronously |

## CD

| Stage | Responsibility |
|---|---|
| Initialize Deployment | Clean workspace, validate mode/input and identify manual requester |
| Verify CI Build | Require successful CI in DEPLOY mode |
| Verify Target CD Build | Require earlier successful CD in ROLLBACK mode |
| Retrieve Release Artifact | Copy CI manifest or extract release from historical CD record |
| Validate Release Metadata | Verify schema, identity, commit and digest |
| Checkout Exact Git Revision | Retrieve Compose at the release's commit |
| Environment Check | Verify deployment tools and Engine |
| Deployment Preparation | Validate Compose contract, ownership and snapshot current release |
| Verify Previous Successful Deployment | Match observed release to last successful CD (DEPLOY only) |
| Prepare Rollback | Verify current runtime and retrieve historical Compose (DEPLOY only) |
| Ensure Rollback Image | Local-first recovery image check (DEPLOY only) |
| Validate and Archive Recovery Package | Verify and archive recovery inputs (DEPLOY only) |
| Pull Docker Image | Obtain candidate; local-first in manual rollback, verify labels and identity |
| Deploy Application | Recheck resources and replace application using Compose without rebuild |
| Verify Deployment | Check actual runtime, health, version, environment and database read |
| Record Deployment | Archive successful deployment; manual rollback also archives recovery report |

Normal deployment uses `CI_BUILD_NUMBER`; manual rollback uses `TARGET_CD_BUILD_NUMBER`. The default action is DEPLOY. Both paths share deployment and verification stages. Post actions handle failure and diagnostics.
