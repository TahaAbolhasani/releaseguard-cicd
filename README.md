# ReleaseGuard

**Resilient CI/CD with Jenkins, Docker and verified deployment recovery**

![Jenkins](https://img.shields.io/badge/Jenkins-CI%2FCD-D24939?logo=jenkins&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-Immutable%20images-2496ED?logo=docker&logoColor=white) ![Python](https://img.shields.io/badge/Python-Flask-3776AB?logo=python&logoColor=white)

A hands-on engineering portfolio demonstrating automated releases, exact artifact provenance, runtime validation and automatic/manual rollback using a Flask task manager as the workload.

> This is a local production-style lab, not a public-cloud production service. The public repository is a source snapshot of the tested private lab; historical build numbers below refer to that lab.

## Architecture

```mermaid
flowchart LR
    G[GitHub] -->|SCM polling| C[Jenkins CI]
    C -->|Tested source| B[Docker build and smoke test]
    B -->|Push and verify digest| R[Docker Hub]
    B -->|Archive release.json| A[Jenkins artifacts]
    A -->|Exact CI release| D[Jenkins CD]
    R -->|Pull by digest| D
    H[Historical successful CD] -->|Manual rollback target| D
    D -->|Compose| P[Application container]
    P --- V[(Persistent SQLite volume)]
    P --> Q{Runtime checks}
    Q -->|Pass| S[deployment.json]
    Q -->|Failed DEPLOY| X[Restore verified release]
    X --> Y[Verify and archive rollback.json]
```

## Engineering highlights

- Dedicated Python, Docker and deployment agents with independent workspaces.
- Six automated tests, JUnit results and container smoke tests.
- Exact tested source transfer via stash/unstash; Docker image labels and verified registry digest.
- Separate CI and CD pipelines: CD never rebuilds the application image.
- Preflight checks and recovery package preparation before normal deployment.
- Automatic rollback after failed runtime verification; manual rollback by successful historical CD build.
- Persistent external volume, non-root application container, scoped registry credentials and audit artifacts.

## Demonstrated results

| Lab scenario | Evidence | Outcome |
|---|---|---|
| Invalid manual rollback target | CD #13 | Rejected before mutation |
| Manual rollback | CD #14, v1.0.7 to v1.0.5 | Success |
| Automatic deployment after rollback | CI #21 / CD #15 | Success |
| Intentionally unhealthy v1.0.8 | CI #22 / CD #16 | HTTP 503; deployment failed |
| Automatic recovery to v1.0.7 | CD #16 | Recovery verified; CD remains failed |
| Healthy source restoration | CI #23 / CD #17 | Success; 6 tests passed |

## Run the application locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -v
python run.py
```

Open http://127.0.0.1:5000. For Docker-only development:

```bash
docker build -t releaseguard-demo .
docker run --rm -p 127.0.0.1:8081:5000 releaseguard-demo
```

The full Jenkins pipeline requires separately configured agents, credentials, registry and a verified initial deployment. See the setup notes before running CD. Do not attach this portfolio pipeline to an existing production lab without isolating its resources.

## Documentation

- [Architecture and setup](docs/architecture.md)
- [CI and CD stages](docs/pipelines.md)
- [Rollback and six failure scenarios](docs/recovery.md)
- [Verified evidence and limitations](docs/evidence.md)

## Limitations

Single-host deployment is not zero-downtime or high availability. Application rollback does not restore database snapshots or guarantee schema compatibility. Registry fallback is implemented but was not independently fault-injected. Docker socket access is highly privileged. The public snapshot itself has not been independently run end-to-end.
