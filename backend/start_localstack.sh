#!/usr/bin/env bash

#A very minimal script to start LocalStack in a Docker container. :)'''
#The intended effect was to keep integration.yml as minimal as possible'''

set -euo pipefail

LOCALSTACK_PORT=4566
DOCKER_IMAGE="localstack/localstack:2026.12.0"

if [[ -z "${LOCALSTACK_AUTH_TOKEN:-}" ]]; then
    echo "ERROR: LOCALSTACK_AUTH_TOKEN is missing."
    exit 1
fi

docker run -d \ 
    --name frostgrid-localstack \
    -p "${LOCALSTACK_PORT}:4566" \
    -e SERVICES=dynamodb,sns,sqs,events,lambda,apigateway,iam,logs \
    -e AWS_DEFAULT_REGION=us-east-1 \
    -e LOCALSTACK_AUTH_TOKEN="${LOCALSTACK_AUTH_TOKEN:-}" \
    -v /var/run/docker.sock:/var/run/docker.sock \
    "${DOCKER_IMAGE}"
