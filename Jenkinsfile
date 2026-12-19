
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
        timeout(time: 30, unit: 'MINUTES')
        skipDefaultCheckout(true)
    }

    parameters {
        booleanParam(
            name: 'DEPLOY_TO_K8S',
            defaultValue: false,
            description: 'Deploy to the AWS Kubernetes cluster'
        )
    }

    environment {
        IMAGE_REPOSITORY = 'tarunjuneja06/incident-management-api'
        K8S_NAMESPACE = 'incident-management'
        K8S_DEPLOYMENT = 'fastapi'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm

                script {
                    env.GIT_SHORT_SHA = sh(
                        script: 'git rev-parse --short=8 HEAD',
                        returnStdout: true
                    ).trim()

                    env.IMAGE_TAG = "ci-${env.BUILD_NUMBER}-${env.GIT_SHORT_SHA}"
                    env.IMAGE_NAME = "${env.IMAGE_REPOSITORY}:${env.IMAGE_TAG}"
                    env.MIGRATION_JOB = "alembic-${env.IMAGE_TAG}"
                }

                sh '''
                    echo "Git commit: $GIT_SHORT_SHA"
                    echo "Docker image: $IMAGE_NAME"
                '''
            }
        }


stage('Test') {
    steps {
        sh '''
            set -eu

            tar -cf - \
                app \
                tests \
                requirements.txt \
                migrations \
                alembic.ini \
            | docker run --rm -i python:3.12-slim \
                sh -c '
                    set -eu

                    mkdir -p /workspace
                    tar -xf - -C /workspace
                    cd /workspace

                    pip install --no-cache-dir \
                        -r requirements.txt

                    export DATABASE_URL="sqlite:///./test.db"

                    python -m pytest -v
                '
        '''
    }
}

        stage('Build Docker Image') {
            steps {
                sh '''
                    set -eu

                    docker build \
                        --tag "$IMAGE_NAME" \
                        .
                '''
            }
        }

        stage('Publish Docker Image') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USERNAME',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        set +x
                        set -eu

                        export DOCKER_CONFIG="$(mktemp -d)"

                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT

                        printf '%s' "$DOCKERHUB_TOKEN" | \
                            docker login \
                                --username "$DOCKERHUB_USERNAME" \
                                --password-stdin

                        docker push "$IMAGE_NAME"

                        docker logout
                    '''
                }
            }
        }

        stage('Database Migration') {
            when {
                expression {
                    return params.DEPLOY_TO_K8S
                }
            }

            steps {
                withCredentials([
                    file(
                        credentialsId: 'kubernetes-kubeconfig',
                        variable: 'KUBECONFIG'
                    )
                ]) {
                    sh '''
                        set -eu

                        sed \
                            -e "s|name: alembic-migration$|name: $MIGRATION_JOB|" \
                            -e "s|image: .*|image: $IMAGE_NAME|" \
                            kubernetes/jobs/alembic-migration.yaml \
                            | kubectl create -f -

                        if ! kubectl wait \
                            --for=condition=complete \
                            "job/$MIGRATION_JOB" \
                            -n "$K8S_NAMESPACE" \
                            --timeout=360s
                        then
                            kubectl describe job "$MIGRATION_JOB" \
                                -n "$K8S_NAMESPACE" || true

                            kubectl logs "job/$MIGRATION_JOB" \
                                -n "$K8S_NAMESPACE" || true

                            exit 1
                        fi

                        kubectl logs "job/$MIGRATION_JOB" \
                            -n "$K8S_NAMESPACE"
                    '''
                }
            }
        }

        stage('Deploy to Kubernetes') {
            when {
                expression {
                    return params.DEPLOY_TO_K8S
                }
            }

            steps {
                withCredentials([
                    file(
                        credentialsId: 'kubernetes-kubeconfig',
                        variable: 'KUBECONFIG'
                    )
                ]) {
                    sh '''
                        set -eu

                        kubectl set image \
                            "deployment/$K8S_DEPLOYMENT" \
                            "fastapi=$IMAGE_NAME" \
                            -n "$K8S_NAMESPACE"

                        kubectl rollout status \
                            "deployment/$K8S_DEPLOYMENT" \
                            -n "$K8S_NAMESPACE" \
                            --timeout=300s
                    '''
                }
            }
        }

        stage('Verify Deployment') {
            when {
                expression {
                    return params.DEPLOY_TO_K8S
                }
            }

            steps {
                withCredentials([
                    file(
                        credentialsId: 'kubernetes-kubeconfig',
                        variable: 'KUBECONFIG'
                    )
                ]) {
                    sh '''
                        set -eu

                        DEPLOYED_IMAGE="$(kubectl get \
                            "deployment/$K8S_DEPLOYMENT" \
                            -n "$K8S_NAMESPACE" \
                            -o jsonpath='{.spec.template.spec.containers[?(@.name=="fastapi")].image}')"

                        test "$DEPLOYED_IMAGE" = "$IMAGE_NAME"

                        kubectl get deployments,pods,svc,jobs \
                            -n "$K8S_NAMESPACE"

                        echo "Verified image: $DEPLOYED_IMAGE"
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "Pipeline completed successfully."
        }

        failure {
            echo "Pipeline failed. Review the console output."
        }

        always {
            sh '''
                if [ -n "${IMAGE_NAME:-}" ]; then
                    docker image rm "$IMAGE_NAME" || true
                fi
            '''

            deleteDir()
        }
    }
}

