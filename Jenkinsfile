pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install dependencies') {
            steps {
                sh 'python3 -m venv .venv'
                sh '.venv/bin/python -m pip install --upgrade pip'
                sh '.venv/bin/python -m pip install -r requirements.txt'
            }
        }

        stage('Run unit tests') {
            steps {
                sh 'xvfb-run -a .venv/bin/python -m pytest -v --junitxml=test-results.xml'
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'test-results.xml'
            archiveArtifacts allowEmptyArchive: true, artifacts: 'test-results.xml'
        }
        success {
            script {
                notifyWebex('SUCCESS')
            }
        }
        failure {
            script {
                notifyWebex('FAILURE')
            }
        }
        unstable {
            script {
                notifyWebex('UNSTABLE')
            }
        }
        aborted {
            script {
                notifyWebex('ABORTED')
            }
        }
    }
}

def notifyWebex(String result) {
    withCredentials([
        string(credentialsId: 'webex-bot-token', variable: 'WEBEX_BOT_TOKEN'),
        string(credentialsId: 'webex-room-id', variable: 'WEBEX_ROOM_ID')
    ]) {
        withEnv([
            "CI_STATUS=${result}",
            'CI_REPOSITORY=johnandreicalderoncics-blip/mapquest-app',
            "CI_BRANCH=${env.CHANGE_BRANCH ?: env.BRANCH_NAME ?: env.GIT_BRANCH ?: 'unknown'}",
            "CI_COMMIT=${env.GIT_COMMIT ?: 'unknown'}",
            "CI_BUILD_NUMBER=${env.BUILD_NUMBER ?: 'unknown'}",
            "CI_BUILD_URL=${env.BUILD_URL ?: 'unknown'}"
        ]) {
            sh 'python3 scripts/notify_webex.py'
        }
    }
}
