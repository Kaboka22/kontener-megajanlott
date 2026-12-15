# wuum9chw

Helm chart a kétrétegű webalkalmazáshoz: nginx frontend, Python backend, HPA, terhelésgenerátor.

Telepítés és frissítés a repó gyökeréből:

```bash
./deploy.sh
```

Eltávolítás:

```bash
helm uninstall webapp -n wuum9c
```

A beállítások a values.yaml fájlban vannak:

| Érték | Kezdőérték |
|---|---|
| python.image.repository, python.image.tag | kaboka22/python-homework, 2.0 |
| python.replicas | 2 |
| python.service.port | 8642 |
| python.resources | 100m / 500m CPU, 128Mi / 256Mi memória |
| hpa.minReplicas, hpa.maxReplicas | 2, 5 |
| hpa.targetCPUUtilizationPercentage | 50 |
| nginx.image | nginx:1.27 |
| nginx.replicas | 1 |
| nginx.service.nodePort | 30642 |
| nginx.resources | 50m / 250m CPU, 64Mi / 128Mi memória |
| loadGenerator.replicas | 1 |
| loadGenerator.resources | 50m / 200m CPU, 64Mi / 128Mi memória |
| loadGenerator.config.requestInterval | 10 |
| loadGenerator.config.computeDuration | 5 |
| loadGenerator.config.concurrentRequests | 3 |
