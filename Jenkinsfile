pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('저장소 받기') {
            steps {
                checkout scm
            }
        }

        stage('환경 파일 배치') {
            steps {
                withCredentials([file(credentialsId: 'research-backend-env', variable: 'ENV_FILE')]) {
                    sh '''
                        set -eu
                        if [ -f docker-compose.yml ]; then
                            APP_DIR=.
                        elif [ -f thesis_agent_project/docker-compose.yml ]; then
                            APP_DIR=thesis_agent_project
                        else
                            echo "docker-compose.yml 을 찾지 못했습니다."
                            exit 1
                        fi
                        cp "$ENV_FILE" "$APP_DIR/.env"
                        chmod 600 "$APP_DIR/.env"
                        printf '%s\n' "$APP_DIR" > "$WORKSPACE/.jenkins-app-dir"
                    '''
                }
            }
        }

        stage('이미지 빌드와 실행') {
            steps {
                sh '''
                    set -eu
                    APP_DIR=$(cat "$WORKSPACE/.jenkins-app-dir")
                    cd "$APP_DIR"
                    docker compose up -d --build
                '''
            }
        }

        stage('동작 확인') {
            steps {
                sh '''
                    set -eu
                    APP_DIR=$(cat "$WORKSPACE/.jenkins-app-dir")
                    cd "$APP_DIR"
                    ok=0
                    for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do
                        if docker compose exec -T web wget -qO- http://127.0.0.1/api/health; then
                            echo
                            ok=1
                            break
                        fi
                        sleep 5
                    done
                    if [ "$ok" -ne 1 ]; then
                        echo "web 컨테이너의 /api/health 응답이 없습니다."
                        docker compose ps
                        exit 1
                    fi
                '''
            }
        }
    }

    post {
        success {
            echo '배포가 끝났습니다. 화면 주소는 http://127.0.0.1:8080 입니다.'
        }
        failure {
            sh '''
                if [ -f "$WORKSPACE/.jenkins-app-dir" ]; then
                    APP_DIR=$(cat "$WORKSPACE/.jenkins-app-dir")
                    cd "$APP_DIR"
                fi
                docker compose ps || true
            '''
        }
    }
}
