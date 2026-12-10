# Architecture and setup

The Jenkins Controller orchestrates jobs and stores archived artifacts. The Python agent runs tests; the Docker agent builds, smoke-tests and publishes images; the deploy agent validates and replaces the running application. Agents have independent workspaces even when their paths look identical. Docker and deploy agents share a Docker Engine through its socket (Docker-outside-of-Docker, not isolated Docker daemons).

## Lab configuration

| Component | Lab value |
|---|---|
| CI job | `devops-task-manager-ci` |
| CD job | `devops-task-manager-cd` |
| CI definition | `Jenkinsfile` |
| CD definition | `deploy/Jenkinsfile.cd` |
| Agent labels | `python`, `docker-builder`, `docker-deployer` |
| Credentials IDs | `github-readonly`, `dockerhub-push`, `dockerhub-pull` |
| Compose project | `task-manager-production` |
| Container | `task-manager-prod` |
| External network | `production-network` |
| External volume | `task-manager-prod-data` |
| Database | `/data/tasks.db` |
| Host endpoint | `127.0.0.1:5002` |

## Reproduction notes

Use a separate Jenkins instance or isolated lab. Configure Pipeline jobs from SCM, branch main, with the script paths above. Configure the required agent labels and tools (Python/Git on the test agent; Docker CLI, Buildx, Git and Python for image publishing and metadata on the build agent; Docker CLI, Compose, jq, Git and curl on the deployment agent). Install the Pipeline, Git, Credentials Binding, Copy Artifact and JUnit functionality. Configure credentials using your own tokens; use write access only for CI registry publishing and read-only access for CD. Replace the registry repository and SCM references with your own. Never publish actual tokens or Jenkins home.

The CD pipeline intentionally requires an existing verified deployment and matching successful deployment artifact. A separate initial bootstrap procedure is needed; this snapshot does not include a turnkey bootstrap or reproduce the private lab's archived builds. Do not manufacture a successful historical record. The original lab's job names, registry and resource names are retained as examples and require review before execution.

## Artifact flow

CI archives `release.json` and test reports; CD copies the exact successful CI build's artifact into its workspace. CD archives `previous-release.json`, historical Compose files and successful `deployment.json`. A recovery attempt archives `rollback.json`. Manual rollback retrieves the selected CD build's `deployment.json` and extracts its nested release metadata. In the lab, archived files are stored beneath `/var/jenkins_home/jobs/<job>/builds/<number>/archive/` on the controller; workspace files live on agents. The controller's persistent storage and registry retention are therefore important recovery dependencies.
