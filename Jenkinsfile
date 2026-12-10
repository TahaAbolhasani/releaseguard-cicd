/*
 * PROJECT: DevOps Task Manager
 * PURPOSE: Automated CI, Docker packaging, smoke testing, registry publishing
 *          and immutable release metadata generation
 *
 * INFRASTRUCTURE:
 *   Controller:   jenkins
 *   CI agent:     jenkins-python-agent (label: python)
 *   Docker agent: jenkins-docker-agent (label: docker-builder)
 *   SCM:          GitHub private repository, main branch
 *   Docker:       Shared Docker Desktop Engine (DooD)
 *
 * WORKFLOW:
 *   Git push -> SCM polling -> Checkout -> Dependencies
 *   -> Version Metadata -> Test -> Publish Reports
 *   -> Stash -> Unstash -> Docker Build -> Image Tags -> Smoke Test
 *   -> Safe Container Cleanup -> Registry Publishing -> Digest Verification
 *   -> Authentication Cleanup -> Generate release.json -> Archive Artifact
 *
 * NOTE:
 *   This pipeline builds, smoke-tests and publishes images.
 *   It archives release metadata for future CD.
 *   It does not deploy or replace the running application.
 */

pipeline {

    // No global agent is reserved for the entire pipeline.
    // Each major stage selects its own specialized agent.
    agent none

    options {

        // Disable automatic workspace checkout.
        // We explicitly retrieve source code using checkout scm.
        skipDefaultCheckout()

        // Skip subsequent stages if the build becomes UNSTABLE.
        skipStagesAfterUnstable()

        // Prevent simultaneous executions of this pipeline.
        disableConcurrentBuilds()

        // Allow only the dedicated CD job to copy CI artifacts.
        copyArtifactPermission('devops-task-manager-cd')
    }

    triggers {

        // Poll the configured Git repository every two minutes.
        // H distributes scheduling based on the Jenkins job name.
        // A detected SCM change triggers a new build.
        pollSCM('H/2 * * * *')
    }

    environment {

        // Global environment variable for the Docker image name.
        IMAGE_NAME = 'devops-task-manager'

        // Remote private Docker Hub repository (not a credential).
        REGISTRY_IMAGE = 'docker.io/tahaabolhasani/devops-task-manager'
    }

    stages {

        // =====================================================
        // PHASE 1: CONTINUOUS INTEGRATION
        // Execution environment: Python agent
        // =====================================================

        stage('Continuous Integration') {

            // Select an available agent matching the python label.
            agent {
                label 'python'
            }

            // Nested sequential stages share the parent stage's
            // agent allocation, executor and workspace.
            stages {

                // ---------------------------------------------
                // CI 1: SOURCE CODE CHECKOUT
                // ---------------------------------------------

                stage('Checkout') {
                    steps {

                        // Retrieve source code using the Pipeline
                        // job's SCM configuration:
                        //
                        // Repository: devops-task-manager
                        // Branch: main
                        // Credential ID: github-readonly
                        //
                        // The GitHub PAT is managed by Jenkins
                        // Credentials, not stored in this file.
                        checkout scm
                    }
                }

                // ---------------------------------------------
                // CI 2: ENVIRONMENT VALIDATION
                // ---------------------------------------------

                stage('Environment Check') {
                    steps {

                        // Execute shell commands on the Python agent.
                        sh '''
                            # Jenkins built-in environment variables.
                            echo "Node: $NODE_NAME"
                            echo "Build: $BUILD_NUMBER"
                            echo "Workspace: $WORKSPACE"

                            # Identify the container.
                            hostname

                            # Identify the Linux user.
                            whoami

                            # Display the current working directory.
                            pwd

                            # Verify required tools.
                            python3 --version
                            git --version
                        '''
                    }
                }

                // ---------------------------------------------
                // CI 3: DEPENDENCY INSTALLATION
                // ---------------------------------------------

                stage('Install Dependencies') {
                    steps {

                        sh '''
                            # Create or reuse a virtual environment.
                            python3 -m venv .venv

                            # Install application and test dependencies
                            # using the virtual environment interpreter.
                            .venv/bin/python -m pip install -r requirements.txt

                            # Check dependency compatibility.
                            .venv/bin/python -m pip check
                        '''
                    }
                }

                // ---------------------------------------------
                // CI 4: VERSION METADATA
                // ---------------------------------------------

                stage('Version Metadata') {
                    steps {

                        // script allows Groovy logic inside
                        // a Declarative Pipeline.
                        script {

                            // Capture the exact checked-out Git commit.
                            // returnStdout captures command output.
                            // trim removes surrounding whitespace.
                            env.SOURCE_SHA = sh(
                                script: 'git rev-parse HEAD',
                                returnStdout: true
                            ).trim()

                            // Use the first 12 characters of the SHA
                            // to create a readable Docker tag.
                            env.SHORT_SHA = env.SOURCE_SHA.take(12)

                            // Read the application version from run.py.
                            //
                            // IMPORTANT:
                            // Use .venv/bin/python because run.py
                            // imports Flask.
                            //
                            // This stage must execute after
                            // dependency installation.
                            env.APP_VERSION = sh(
                                script: ".venv/bin/python -c 'import run; print(run.VERSION)'",
                                returnStdout: true
                            ).trim()

                            // Verify that the version follows our
                            // expected numeric X.Y.Z format.
                            if (!(env.APP_VERSION ==~ /[0-9]+[.][0-9]+[.][0-9]+/)) {
                                error("Invalid application version: ${env.APP_VERSION}")
                            }
                        }

                        // These environment variables remain available
                        // when Jenkins moves to the Docker agent.
                        sh '''
                            echo "===== VERSION METADATA ====="
                            echo "Application version: $APP_VERSION"
                            echo "Git revision: $SOURCE_SHA"
                            echo "Short Git revision: $SHORT_SHA"
                            echo "Jenkins build: $BUILD_NUMBER"
                        '''
                    }
                }

                // ---------------------------------------------
                // CI 5: AUTOMATED TESTING
                // ---------------------------------------------

                stage('Test') {
                    steps {

                        sh '''
                            # Create the report directory.
                            mkdir -p reports

                            # Remove the previous build's XML report.
                            # Prevent publishing stale test results.
                            rm -f reports/test-results.xml

                            # Execute the automated application tests.
                            #
                            # -v: verbose output.
                            # --junitxml: generate a structured report.
                            #
                            # Exit code 0: success.
                            # Non-zero exit code: command failure.
                            .venv/bin/python -m pytest -v --junitxml=reports/test-results.xml
                        '''
                    }

                    // Stage-level post actions.
                    post {

                        // Attempt to publish reports even if tests fail.
                        always {

                            // Publish structured Jenkins test results.
                            junit 'reports/test-results.xml'

                            // Preserve the original XML report
                            // as a downloadable build artifact.
                            archiveArtifacts(
                                artifacts: 'reports/test-results.xml',

                                // Record a content fingerprint
                                // for artifact traceability.
                                fingerprint: true
                            )
                        }
                    }
                }

                // ---------------------------------------------
                // CI 6: TRANSFER TESTED SOURCE CODE
                // ---------------------------------------------

                stage('Stash Tested Source') {
                    steps {

                        // Verify required Docker build files.
                        // Fail early if any required file is missing.
                        sh '''
                            test -f Dockerfile
                            test -f .dockerignore
                            test -f requirements.txt
                            test -f run.py
                            test -d app
                        '''

                        // Temporarily save selected source files.
                        //
                        // The Docker agent will restore these files
                        // later during the same pipeline execution.
                        //
                        // Do not transfer .venv, Git metadata,
                        // local databases or generated test reports.
                        stash(
                            name: 'tested-source',

                            includes: 'run.py,app/**,requirements.txt,Dockerfile,.dockerignore',

                            excludes: '**/__pycache__/**,**/*.pyc,**/*.db,**/*.sqlite3,**/.env'
                        )
                    }
                }
            }

            // CI phase completed.
            // Jenkins releases the Python executor.
            // The Python agent container remains running.
        }

        // =====================================================
        // PHASE 2: DOCKER IMAGE BUILDING
        // Execution environment: Docker agent
        // =====================================================

        stage('Build Docker Image') {

            // Select the dedicated Docker-capable agent.
            //
            // This agent has Docker CLI, Buildx and access to
            // the shared Docker Engine through the mounted socket.
            agent {
                label 'docker-builder'
            }

            steps {

                // Clean the Docker agent's current workspace.
                //
                // Prevent old files from contaminating this build.
                // Does not remove Docker images or containers.
                deleteDir()

                // Restore the exact selected application files
                // saved by the Python agent in this pipeline run.
                //
                // A second Git checkout is not required.
                unstash 'tested-source'

                sh '''
                    echo "===== DOCKER BUILD ENVIRONMENT ====="

                    # Verify agent identity.
                    echo "Node: $NODE_NAME"
                    echo "Workspace: $WORKSPACE"

                    hostname
                    whoami

                    # Display restored source files.
                    ls -la

                    # Verify Docker client and server connectivity.
                    docker version

                    echo "===== IMAGE VERSION METADATA ====="

                    # Metadata captured earlier on the Python agent.
                    echo "Image name: $IMAGE_NAME"
                    echo "Application version: $APP_VERSION"
                    echo "Git revision: $SOURCE_SHA"
                    echo "Short revision: $SHORT_SHA"
                    echo "Jenkins build: $BUILD_NUMBER"

                    echo "===== BUILD DOCKER IMAGE ====="

                    # Build ONE image with THREE tags.
                    #
                    # Tag 1: Jenkins build number.
                    # Tag 2: Application version + build number.
                    # Tag 3: Short Git commit SHA.
                    #
                    # Docker labels store metadata inside the image.
                    #
                    # Docker CLI requests the build through:
                    # /var/run/docker.sock
                    #
                    # Docker Engine / BuildKit constructs the image.
                    # The image is stored by the shared Docker Engine,
                    # not inside this agent's workspace.

                    docker build \\
                        -t "$IMAGE_NAME:ci-$BUILD_NUMBER" \\
                        -t "$IMAGE_NAME:$APP_VERSION-ci-$BUILD_NUMBER" \\
                        -t "$IMAGE_NAME:git-$SHORT_SHA" \\
                        --label "org.opencontainers.image.version=$APP_VERSION" \\
                        --label "org.opencontainers.image.revision=$SOURCE_SHA" \\
                        --label "ci.jenkins.build-number=$BUILD_NUMBER" \\
                        .

                    echo "===== VERIFY BUILT IMAGE ====="

                    # Inspect the generated image.
                    docker image inspect "$IMAGE_NAME:ci-$BUILD_NUMBER"

                    # Display only the image metadata labels.
                    docker image inspect "$IMAGE_NAME:ci-$BUILD_NUMBER" --format '{{json .Config.Labels}}'

                    # List available application images.
                    docker images "$IMAGE_NAME"

                    echo "===== IMAGE BUILD COMPLETED ====="
                '''

                // Capture the local image index ID for this pipeline run.
                // This environment value survives separate sh calls and
                // agent allocations; a normal shell variable would not.
                script {
                    env.BUILT_IMAGE_ID = sh(
                        script: 'docker image inspect "$IMAGE_NAME:ci-$BUILD_NUMBER" --format "{{.Id}}"',
                        returnStdout: true
                    ).trim()

                    // Fail early if the identity is missing or malformed.
                    if (!(env.BUILT_IMAGE_ID ==~ /sha256:[a-f0-9]{64}/)) {
                        error('Invalid built image ID')
                    }

                    echo "Captured built image ID: ${env.BUILT_IMAGE_ID}"
                }
            }

            // Jenkins releases the Docker executor.
            // The Docker agent container remains running.
        }


        // =====================================================
        // PHASE 3: CONTAINER SMOKE TEST
        // Validate the actual packaged application at runtime.
        // =====================================================

        stage('Container Smoke Test') {

            // Select the agent that has access to Docker Engine.
            agent {
                label 'docker-builder'
            }

            options {

                // Prevent the smoke test from running indefinitely.
                timeout(time: 2, unit: 'MINUTES')
            }

            environment {

                // Use a build-specific temporary container name.
                // This avoids interfering with the existing app.
                SMOKE_CONTAINER = "task-manager-ci-smoke-${env.BUILD_NUMBER}"
            }

            steps {

                sh '''
                    echo "===== CONTAINER SMOKE TEST ====="

                    echo "Image tag: $IMAGE_NAME:ci-$BUILD_NUMBER"
                    echo "Exact image ID: $BUILT_IMAGE_ID"
                    echo "Container: $SMOKE_CONTAINER"
                    echo "Expected version: $APP_VERSION"

                    # Start the exact image built by this pipeline.
                    # No host port needs to be published.
                    docker run -d \\
                        --name "$SMOKE_CONTAINER" \\
                        --label "ci.jenkins.build-tag=$BUILD_TAG" \\
                        "$BUILT_IMAGE_ID"

                    # In this lab the captured image ID
                    # is an OCI index ID; container .Image may instead
                    # identify the platform image config, so do not
                    # compare those two different kinds of identifiers.
                    # Passing the content-addressed ID to docker run
                    # avoids resolving a mutable tag again.

                    echo "===== WAITING FOR APPLICATION ====="

                    # Track whether the application becomes ready.
                    READY=0

                    # Retry the health endpoint up to 15 times.
                    for attempt in $(seq 1 15); do

                        echo "Health check attempt: $attempt"

                        # A stopped container cannot become ready by waiting.
                        RUNNING=$(docker inspect --format '{{.State.Running}}' "$SMOKE_CONTAINER")
                        if [ "$RUNNING" != "true" ]; then
                            echo "Smoke test container stopped unexpectedly."
                            exit 1
                        fi

                        # Execute an HTTP health check inside
                        # the temporary application container.
                        if docker exec "$SMOKE_CONTAINER" python -c '
import urllib.request
import json

response = urllib.request.urlopen(
    "http://127.0.0.1:5000/health",
    timeout=2
)

data = json.loads(response.read())

assert response.status == 200
assert data["status"] == "healthy"

print("Health check PASSED")
'; then

                            READY=1
                            break

                        fi

                        # Allow additional startup time.
                        sleep 2

                    done

                    # Fail the stage if readiness was not achieved.
                    if [ "$READY" -ne 1 ]; then
                        echo "Application failed to become ready."
                        exit 1
                    fi

                    echo "===== VERIFY APPLICATION VERSION ====="

                    # Pass expected metadata into the process
                    # started inside the application container.
                    docker exec \\
                        -e EXPECTED_VERSION="$APP_VERSION" \\
                        "$SMOKE_CONTAINER" \\
                        python -c '
import urllib.request
import json
import os

response = urllib.request.urlopen(
    "http://127.0.0.1:5000/version",
    timeout=5
)

data = json.loads(response.read())

assert response.status == 200
assert data["version"] == os.environ["EXPECTED_VERSION"]
assert data["environment"] == "container"

print("Version check PASSED")
print("Application version:", data["version"])
print("Runtime environment:", data["environment"])
'

                    echo "===== SMOKE TEST PASSED ====="
                '''
            }

            // Attempt cleanup regardless of the test result.
            post {
                always {

                    sh '''
                        echo "===== SMOKE TEST CLEANUP ====="

                        # Query Docker first. A daemon/API failure must not
                        # be mistaken for a missing container.
                        CONTAINER_ID=$(docker ps -aq --filter "name=^/${SMOKE_CONTAINER}$")

                        if [ -n "$CONTAINER_ID" ]; then

                            # Verify ownership before removing anything.
                            OWNER=$(docker inspect --format '{{index .Config.Labels "ci.jenkins.build-tag"}}' "$CONTAINER_ID")
                            if [ "$OWNER" != "$BUILD_TAG" ]; then
                                echo "Refusing cleanup: container belongs to another build."
                                exit 1
                            fi

                            # Log collection is best effort; removal must
                            # still be attempted if logs cannot be read.
                            docker logs "$CONTAINER_ID" || true
                            docker rm -f "$CONTAINER_ID"

                        else
                            echo "No smoke test container found."
                        fi

                        echo "===== CLEANUP COMPLETED ====="
                    '''
                }
            }
        }


        // =====================================================
        // PHASE 4: DOCKER REGISTRY PUBLISHING
        // Runs only after CI, image build, smoke test and cleanup.
        // =====================================================

        stage('Publish Docker Image') {

            // Reallocate the Docker agent. The image is already
            // in the shared engine; no checkout or unstash needed.
            agent {
                label 'docker-builder'
            }

            options {
                // Bound the stage, including agent allocation.
                timeout(time: 10, unit: 'MINUTES')
            }

            // Require a successful result before allocating this agent.
            when {
                beforeAgent true
                expression { currentBuild.currentResult == 'SUCCESS' }
            }

            steps {
                // Remove any old digest handoff from a reused workspace.
                // Clear the pipeline value before starting publication.
                script {
                    env.RELEASE_DIGEST = ''
                }
                sh 'rm -f release-digest.txt release.json'

                // Bind the stored username and PAT only for this block.
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-push',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    // Single-quoted Groovy string: let the shell expand
                    // variables, rather than interpolating secrets in Groovy.
                    sh '''
                        set +x
                        set -e

                        echo "===== REGISTRY PUBLISHING ====="
                        echo "Node: $NODE_NAME"
                        echo "Local image: $IMAGE_NAME:ci-$BUILD_NUMBER"
                        echo "Remote repository: $REGISTRY_IMAGE"
                        echo "Application version: $APP_VERSION"

                        # Create a private temporary client configuration.
                        # This does not change Docker Engine image storage.
                        DOCKER_CONFIG=$(mktemp -d)
                        export DOCKER_CONFIG

                        # Preserve the publishing result when cleaning up.
                        cleanup() {
                            ORIGINAL_STATUS=$?
                            trap - EXIT
                            echo "===== AUTHENTICATION CLEANUP ====="

                            # Best-effort logout; still attempt file removal.
                            if ! docker logout; then
                                echo "WARNING: Docker logout failed. Check credential helper state."
                            fi

                            # Remove only the directory created by mktemp.
                            if rm -rf -- "$DOCKER_CONFIG"; then
                                echo "Temporary Docker configuration removed."
                            else
                                echo "ERROR: Failed to remove Docker configuration."
                                exit 1
                            fi
                            exit "$ORIGINAL_STATUS"
                        }

                        # Cleanup on ordinary shell exit, including failures.
                        # Forced termination or agent loss can prevent cleanup.
                        trap cleanup EXIT

                        echo "===== DOCKER HUB AUTHENTICATION ====="
                        # Feed the token through stdin, never a password argument.
                        printf '%s\\n' "$DOCKERHUB_TOKEN" |
                            docker login \\
                                --username "$DOCKERHUB_USERNAME" \\
                                --password-stdin

                        # Use the same content-addressed ID supplied to
                        # docker run in the preceding smoke test stage.
                        # Never select the publish source by a mutable tag.
                        LOCAL_IMAGE_ID=$(docker image inspect "$BUILT_IMAGE_ID" --format '{{.Id}}')
                        if [ "$LOCAL_IMAGE_ID" != "$BUILT_IMAGE_ID" ]; then
                            echo "ERROR: Built image identity changed."
                            exit 1
                        fi
                        echo "Local image ID: $LOCAL_IMAGE_ID"

                        # In this lab Docker Desktop reports the OCI index
                        # digest as the local image ID (verified in Build 12).
                        # Other image stores may expose a config digest;
                        # the strict comparison below is intentionally
                        # lab-specific and fails closed in that case.
                        REMOTE_DIGEST=""

                        echo "===== TAG AND PUSH VALIDATED IMAGE ====="

                        # All three remote references use the same tested image.
                        # Push each explicitly; never push unrelated local tags.
                        for TAG in \\
                            "ci-$BUILD_NUMBER" \\
                            "$APP_VERSION-ci-$BUILD_NUMBER" \\
                            "git-$SHORT_SHA"
                        do
                            echo "Publishing tag: $TAG"

                            # Retag only: no rebuild and no new image layers.
                            docker tag \\
                                "$LOCAL_IMAGE_ID" \\
                                "$REGISTRY_IMAGE:$TAG"

                            # Publish the manifest/index and any missing blobs.
                            docker push "$REGISTRY_IMAGE:$TAG"

                            # Query the remote registry, not the local store.
                            REMOTE_DIGEST=$(docker buildx imagetools inspect \\
                                "$REGISTRY_IMAGE:$TAG" \\
                                --format '{{.Manifest.Digest}}')
                            echo "Remote digest: $REMOTE_DIGEST"

                            if [ "$LOCAL_IMAGE_ID" != "$REMOTE_DIGEST" ]; then
                                echo "ERROR: Image digest mismatch."
                                exit 1
                            fi
                            echo "Digest verification PASSED: $TAG"
                        done

                        # All three remote digests have now matched the
                        # captured image ID. Write the verified value into
                        # the current Docker agent workspace, not stdout.
                        # Groovy will read it only after this sh step exits
                        # successfully, including the EXIT cleanup trap.
                        printf '%s\\n' "$REMOTE_DIGEST" > release-digest.txt

                        # Multiple pushes are not atomic. Previously pushed
                        # tags remain remote if a subsequent operation fails.
                        echo "===== REGISTRY PUBLISHING COMPLETED ====="
                    '''
                }

                // Credentials are no longer bound here. Read the digest
                // from the same allocated agent and workspace.
                script {
                    env.RELEASE_DIGEST = readFile('release-digest.txt').trim()
                    if (!(env.RELEASE_DIGEST ==~ /sha256:[a-f0-9]{64}/)) {
                        error('Invalid verified registry digest')
                    }
                    if (env.RELEASE_DIGEST != env.BUILT_IMAGE_ID) {
                        error('Verified registry digest differs from built image ID')
                    }
                    echo "Verified release digest: ${env.RELEASE_DIGEST}"
                }

                // The pipeline environment now carries the digest.
                // The temporary handoff file is no longer required.
                sh 'rm -f release-digest.txt'
            }
        }


        // =====================================================
        // PHASE 5: RELEASE METADATA
        // Produce the machine-readable contract between CI and CD.
        // =====================================================

        stage('Generate Release Metadata') {

            // Separate stage-level allocation because agent none is global.
            // Python 3 is already installed on our Docker-capable agent.
            agent {
                label 'docker-builder'
            }

            // Never create a release record after failed CI, smoke tests,
            // container cleanup, registry publication or digest validation.
            when {
                beforeAgent true
                expression { currentBuild.currentResult == 'SUCCESS' }
            }

            steps {

                // Use the verified digest from the previous stage, not a
                // fresh lookup of a potentially mutable registry tag.
                // No registry credentials or second checkout are needed.
                sh '''
                    echo "===== GENERATE RELEASE METADATA ====="

                    # Prevent accidentally archiving a previous build's file.
                    rm -f release.json

                    # A quoted heredoc passes Python source literally to stdin.
                    # Jenkins environment variables are read using os.environ.
                    # The terminating PY must begin at column one.
                    python3 - <<'PY'
import os
import json
import re

# Environment variables survive the Jenkins stage handoff.
# os.environ raises KeyError if a required variable is absent.
image_name = os.environ["IMAGE_NAME"]
registry_image = os.environ["REGISTRY_IMAGE"]
version = os.environ["APP_VERSION"]
build_number = int(os.environ["BUILD_NUMBER"])
source_sha = os.environ["SOURCE_SHA"]
short_sha = os.environ["SHORT_SHA"]
digest = os.environ["RELEASE_DIGEST"]
built_image_id = os.environ["BUILT_IMAGE_ID"]

# Validate the numeric X.Y.Z version convention used in this lab.
# This is not a complete Semantic Versioning validator.
if not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", version):
    raise ValueError("Invalid application version")

# Our repository uses 40-character SHA-1 Git commit identifiers.
if not re.fullmatch(r"[a-f0-9]{40}", source_sha):
    raise ValueError("Invalid Git commit SHA")

# Ensure the short tag is derived from the exact full commit.
if short_sha != source_sha[:12]:
    raise ValueError("Git short SHA mismatch")

# SHA256 contains 64 hexadecimal characters after the prefix.
# Regex checks format, not authenticity or registry availability.
if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
    raise ValueError("Invalid registry digest")

# Require the published index to match the smoke-tested image ID.
# This equality is specific to the image store in our current lab.
if digest != built_image_id:
    raise ValueError("Release digest does not match built image")

if build_number < 1:
    raise ValueError("Invalid Jenkins build number")

if not image_name or not registry_image:
    raise ValueError("Missing application or registry name")

# An @digest reference selects exact content instead of a mutable tag.
image_reference = f"{registry_image}@{digest}"

# A Python dictionary is serialized into a machine-readable JSON object.
# schema_version describes the document format, not the app version.
release = {
    "schema_version": 1,
    "application": image_name,
    "version": version,
    "build_number": build_number,
    "git_commit": source_sha,
    "git_short_sha": short_sha,
    "registry_image": registry_image,
    "tags": [
        f"ci-{build_number}",
        f"{version}-ci-{build_number}",
        f"git-{short_sha}"
    ],
    "digest": digest,
    "image_reference": image_reference
}

# Write in UTF-8; with automatically closes the file.
# Double backslash in the Groovy source preserves Python's newline escape.
with open("release.json", "w", encoding="utf-8") as file:
    json.dump(release, file, indent=4)
    file.write("\\n")

print("Release metadata generated successfully.")
print("Deployment image:", image_reference)
PY

                    # Parse the file again to verify valid JSON syntax.
                    # A nonzero Python exit code fails the Jenkins sh step.
                    echo "===== VALIDATE RELEASE JSON ====="
                    python3 -m json.tool release.json
                '''

                // Archive only after generation and validation succeed.
                // With the default artifact manager, Jenkins copies the
                // file from the agent workspace to controller storage:
                // /var/jenkins_home/jobs/devops-task-manager-ci/builds/
                // BUILD_NUMBER/archive/release.json
                // It survives workspace cleanup while the build is retained.
                // Fingerprinting supports traceability, not a signature.
                archiveArtifacts(
                    artifacts: 'release.json',
                    fingerprint: true,
                    onlyIfSuccessful: true
                )
            }
        }

    }

    // =========================================================
    // PIPELINE-LEVEL POST ACTIONS
    // =========================================================

   
    // =========================================================
    // PIPELINE-LEVEL POST ACTIONS
    // =========================================================

    post {

        // Trigger deployment only when all CI stages succeed.
        success {
            echo 'CI, Docker build, smoke test, registry publishing and release metadata completed successfully!'

            echo "Triggering CD pipeline for CI build #${env.BUILD_NUMBER}"

            // Pass the exact CI build number to the downstream job.
            // The CD pipeline uses this number to retrieve release.json.
            // Do not wait for CD completion because CD verifies that
            // the source CI build has already finished successfully.
            build(
                job: 'devops-task-manager-cd',
                parameters: [
                    string(
                        name: 'CI_BUILD_NUMBER',
                        value: env.BUILD_NUMBER
                    )
                ],
                wait: false
            )

            echo 'CD pipeline trigger submitted successfully.'
        }

        // Do not trigger deployment if CI fails.
        failure {
            echo 'Pipeline failed. Check console output.'
        }

        // Do not trigger deployment if CI becomes unstable.
        unstable {
            echo 'Pipeline unstable. Review test results.'
        }

        // Execute regardless of the final result.
        always {
            echo 'Pipeline execution finished.'
        }
    }

}
