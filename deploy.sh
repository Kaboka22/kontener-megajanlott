#!/bin/sh
set -e

if ! command -v helm >/dev/null; then
    echo "helm is not installed"
    exit 1
fi

helm upgrade --install webapp ./helm/webapp --namespace wuum9c --create-namespace
helm status webapp --namespace wuum9c
