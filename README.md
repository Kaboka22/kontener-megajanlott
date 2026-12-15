# Megajánlott jegy házi feladat – WUUM9C

## 1. Az alkalmazás

Kétrétegű webalkalmazás Kubernetesen, a wuum9c névtérben.

- nginx-frontend: a HTML oldalt szolgálja ki, az /api/ és /health kéréseket a Python backendnek továbbítja.
- python-backend: Flask alkalmazás, végpontjai: /api/message, /api/info, /api/compute, /health.
- python-load-generator: ugyanaz a Docker image load-generator módban, a backend Service-en keresztül hívja az /api/compute végpontot.
- python-hpa: a backend replikaszámát 2 és 5 között állítja a CPU kihasználtság alapján.

## 2. Architektúra

```mermaid
flowchart LR
    B[Böngésző / curl] -->|NodePort 30642| NS[Service nginx-frontend]
    NS --> N[nginx-frontend, 1 replika]
    CM1[ConfigMap nginx-config] -.-> N
    N -->|http://python-backend:8642| PS[Service python-backend, ClusterIP]
    PS --> P[python-backend, 2-5 replika]
    L[python-load-generator, 1 replika] -->|http://python-backend:8642| PS
    CM2[ConfigMap load-generator-config] -.-> L
    H[HPA python-hpa] -.-> P
```

## 3. Docker image

```bash
docker build -t kaboka22/python-homework:1.0 python-app
docker push kaboka22/python-homework:1.0
```

Az üzemmódot az APP_MODE környezeti változó választja ki: server vagy load-generator.

## 4. Telepítés Kubernetes manifestekkel

A manifestek a k8s könyvtárban vannak, az nginx ConfigMap az nginx könyvtár két fájljából készül.

```bash
kubectl create configmap nginx-config --from-file=nginx/ -n wuum9c
kubectl apply -f k8s/
kubectl get all -n wuum9c
```

```text
NAME                                         READY   STATUS    RESTARTS          AGE
pod/nginx-frontend-85c6784ffd-62mdv          1/1     Running   0                 40s
pod/python-backend-8876bf458-2rfrx           1/1     Running   0                 38s
pod/python-backend-8876bf458-tnc7d           1/1     Running   0                 38s
pod/python-load-generator-5bb97664cf-2brpn   1/1     Running   0                 40s

NAME                     TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)        AGE
service/nginx-frontend   NodePort    10.97.165.45    <none>        80:30642/TCP   40s
service/python-backend   ClusterIP   10.101.116.78   <none>        8642/TCP       38s

NAME                                    READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/nginx-frontend          1/1     1            1           40s
deployment.apps/python-backend          2/2     2            2           39s
deployment.apps/python-load-generator   1/1     1            1           40s

NAME                                             REFERENCE                   TARGETS              MINPODS   MAXPODS   REPLICAS   AGE
horizontalpodautoscaler.autoscaling/python-hpa   Deployment/python-backend   cpu: <unknown>/50%   2         5         2          38s
```

A klaszter csak a jump hoston keresztül érhető el, a NodePortot onnan, a node-1 címén hívtam.

Frontend:

```bash
curl http://10.254.0.88:30642/
```

```text
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Kubernetes homework</title>
</head>
<body>
  <h1>Kubernetes homework</h1>
  <button onclick="call('/api/message')">Message</button>
  <button onclick="call('/api/info')">Info</button>
  <button onclick="call('/api/compute?seconds=5')">Compute</button>
```

Backend az nginxen keresztül:

```bash
curl http://10.254.0.88:30642/api/message
curl http://10.254.0.88:30642/api/info
curl http://10.254.0.88:30642/api/info
curl "http://10.254.0.88:30642/api/compute?seconds=5"
curl -i http://10.254.0.88:30642/health
```

```text
{"application":"Kubernetes homework","message":"Hello from Python!"}
{"hostname":"python-backend-8876bf458-tnc7d","version":"1.0"}
{"hostname":"python-backend-8876bf458-2rfrx","version":"1.0"}
{"calculation":"prime numbers","execution_time":5.01,"hostname":"python-backend-8876bf458-nxsm7","result":33438}
HTTP/1.1 200 OK
```

Böngészőből, port továbbítással a jump hoston át:

```bash
ssh -i kulcs.pem -N -L 8080:10.254.0.88:30642 kube@130.127.132.222
```

![Frontend, Info gomb](img/frontend-info.png)

![Frontend, Compute gomb](img/frontend-compute.png)

## 5. Terhelésgenerálás

A load-generator-config ConfigMap értékei envFrom-mal kerülnek a konténerbe.

| Paraméter | Jelentés |
|---|---|
| BACKEND_URL | a backend Service címe |
| REQUEST_INTERVAL | szünet két kéréscsomag között, másodperc |
| COMPUTE_DURATION | egy számítás hossza, másodperc |
| CONCURRENT_REQUESTS | egyszerre küldött kérések száma |

Érték módosítása után:

```bash
kubectl apply -f k8s/load-generator-configmap.yaml
kubectl rollout restart deployment/python-load-generator -n wuum9c
```

| Kísérlet | REQUEST_INTERVAL | COMPUTE_DURATION | CONCURRENT_REQUESTS | CPU | Replika |
|---|---|---|---|---|---|
| alacsony | 10 | 1 | 1 | 18% | 2 |
| közepes | 5 | 2 | 1 | 35% öt replikán | 5 |
| magas | 1 | 10 | 10 | 421% | 5 |

A terhelésgenerátor naplója közepes terhelésnél:

```bash
kubectl logs deployment/python-load-generator -n wuum9c
```

```text
200 {"calculation":"prime numbers","execution_time":2.01,"hostname":"python-backend-8876bf458-lhsnm","result":16644}
200 {"calculation":"prime numbers","execution_time":2.02,"hostname":"python-backend-8876bf458-mbjqt","result":18867}
200 {"calculation":"prime numbers","execution_time":2.0,"hostname":"python-backend-8876bf458-mbjqt","result":17172}
```

## 6. Erőforrások

| Komponens | CPU request | CPU limit | Memória request | Memória limit |
|---|---|---|---|---|
| python-backend | 100m | 500m | 128Mi | 256Mi |
| nginx-frontend | 50m | 250m | 64Mi | 128Mi |
| python-load-generator | 50m | 200m | 64Mi | 128Mi |

Alacsony terhelésnél:

```bash
kubectl top pods -n wuum9c
```

```text
NAME                                     CPU(cores)   MEMORY(bytes)
nginx-frontend-85c6784ffd-62mdv          0m           4Mi
python-backend-8876bf458-lhsnm           1m           26Mi
python-backend-8876bf458-mbjqt           36m          26Mi
python-load-generator-7496cf759c-w5tnj   1m           26Mi
```

1. A request az a CPU mennyiség, amit az ütemező a podnak lefoglal a node-on. A limit az a felső korlát, aminél többet a konténer nem használhat.
2. A limitnél több CPU-t kérő konténert a kernel visszafogja, lassabban fut, de nem áll le.
3. A memória limitet túllépő konténert a kernel leállítja (OOMKilled), a kubelet újraindítja.
4. A HPA a kihasználtságot a request százalékában számolja, request nélkül nincs mihez viszonyítania.
5. A magas terhelésű kísérletben a python-backend podok fogyasztják a legtöbb CPU-t.

## 7. HPA

A HPA a k8s/python-hpa.yaml fájlban van: python-backend Deployment, 2-5 replika, 50% CPU kihasználtság.

Felskálázás magas terhelésnél:

![HPA felskálázás](img/hpa-felskalazas.png)

```bash
kubectl describe hpa python-hpa -n wuum9c
```

```text
Metrics:                                               ( current / target )
  resource cpu on pods  (as a percentage of request):  373% (373m) / 50%
Min replicas:                                          2
Max replicas:                                          5
Deployment pods:                                       5 current / 5 desired
Conditions:
  Type            Status  Reason               Message
  ----            ------  ------               -------
  ScalingLimited  True    TooManyReplicas      the desired replica count is more than the maximum replica count
Events:
  Normal   SuccessfulRescale             5m3s (x3 over 36m)   horizontal-pod-autoscaler  New size: 4; reason: cpu resource utilization (percentage of request) above target
  Normal   SuccessfulRescale             4m47s (x3 over 35m)  horizontal-pod-autoscaler  New size: 5; reason: cpu resource utilization (percentage of request) above target
```

Leskálázás az alacsony terhelés visszaállítása után:

![HPA leskálázás](img/hpa-leskalazas.png)

A kihasználtság a podok átlagos CPU fogyasztása osztva a requesttel. A HPA annyi replikát kér, hogy ez az arány a cél 50% körül legyen: kívánt replika = jelenlegi replika × jelenlegi kihasználtság / cél. A 100m request mellett egy 500m-es limitig terhelt pod 500%-ot mutat, ezért a magas terhelés a maximumig skáláz.

## 8. Hibatűrés

Python pod törlése:

```bash
kubectl delete pod python-backend-8876bf458-lhsnm -n wuum9c
kubectl get pods -n wuum9c
curl http://10.254.0.88:30642/api/info
```

```text
pod "python-backend-8876bf458-lhsnm" deleted

NAME                                     READY   STATUS    RESTARTS          AGE
nginx-frontend-85c6784ffd-62mdv          1/1     Running   0                 47m
python-backend-8876bf458-mbjqt           1/1     Running   0                 46m
python-backend-8876bf458-w26tg           1/1     Running   0                 32s
python-load-generator-78b899579b-bcwjg   1/1     Running   0                 9m39s

{"hostname":"python-backend-8876bf458-mbjqt","version":"1.0"}
```

Nginx pod törlése:

```bash
kubectl delete pod nginx-frontend-85c6784ffd-62mdv -n wuum9c
kubectl get pods -n wuum9c
curl http://10.254.0.88:30642/api/message
```

```text
pod "nginx-frontend-85c6784ffd-62mdv" deleted

NAME                                     READY   STATUS    RESTARTS           AGE
nginx-frontend-85c6784ffd-ck8rk          1/1     Running   0                  16s
python-backend-8876bf458-mbjqt           1/1     Running   0                  48m
python-backend-8876bf458-w26tg           1/1     Running   0                  116s
python-load-generator-78b899579b-bcwjg   1/1     Running   0                  11m

{"application":"Kubernetes homework","message":"Hello from Python!"}
```

- Deployment: leírja a kívánt állapotot (image, replikaszám), és ReplicaSeteken keresztül kezeli a frissítéseket.
- ReplicaSet: gondoskodik róla, hogy mindig a megadott számú pod fusson.
- Service: állandó címet és nevet ad a podok elé, a kéréseket a kész podok között osztja el.
- Pod törlése után a ReplicaSet új podot indít, a Service pedig addig a többi podra irányítja a forgalmat.
- A HPA replikaszáma nem változik a törléstől, a ReplicaSet pótolja a hiányzó podot.

## 9. Frissítések

Nginx oldal módosítása az nginx/index.html fájlban:

```bash
kubectl delete configmap nginx-config -n wuum9c
kubectl create configmap nginx-config --from-file=nginx/ -n wuum9c
kubectl rollout restart deployment/nginx-frontend -n wuum9c
curl http://10.254.0.88:30642/
```

```text
  <h1>Kubernetes homework - WUUM9C</h1>
```

Python alkalmazás frissítése, az /api/message üzenet módosítása után:

```bash
docker build -t kaboka22/python-homework:2.0 python-app
docker push kaboka22/python-homework:2.0
kubectl set image deployment/python-backend python-backend=kaboka22/python-homework:2.0 -n wuum9c
kubectl rollout status deployment/python-backend -n wuum9c
kubectl get pods -n wuum9c
curl http://10.254.0.88:30642/api/message
```

```text
deployment.apps/python-backend image updated
deployment "python-backend" successfully rolled out

NAME                                     READY   STATUS             RESTARTS           AGE
nginx-frontend-97d6756f8-6gbgz           1/1     Running            0                  3m7s
python-backend-b9df9bc49-2ls94           1/1     Running            0                  72s
python-backend-b9df9bc49-45bwr           1/1     Running            0                  102s
python-backend-b9df9bc49-z96h5           1/1     Running            0                  109s
python-load-generator-78b899579b-bcwjg   1/1     Running            0                  16m

{"application":"Kubernetes homework","message":"Hello from Python v2!"}
```

A terhelésgenerátor beállításának módosítása az 5. pont szerint történik.

## 10. Helm

A chart a helm/webapp könyvtárban van, a neve wuum9chw, a release neve webapp.

```bash
helm lint ./helm/webapp
```

```text
==> Linting ./helm/webapp
[INFO] Chart.yaml: icon is recommended

1 chart(s) linted, 0 chart(s) failed
```

```bash
helm template webapp ./helm/webapp --namespace wuum9c
```

Telepítés:

```bash
./deploy.sh
```

```text
Release "webapp" does not exist. Installing it now.
NAME: webapp
LAST DEPLOYED: Tue Dec 15 16:41:50 2026
NAMESPACE: wuum9c
STATUS: deployed
REVISION: 1
TEST SUITE: None
```

![Helm telepítés](img/helm-install.png)

Frissítés, a values.yaml-ben loadGenerator.config.requestInterval 1 helyett 10:

```bash
./deploy.sh
kubectl get configmap load-generator-config -n wuum9c -o yaml
kubectl get pods -n wuum9c
```

```text
Release "webapp" has been upgraded. Happy Helming!
NAME: webapp
LAST DEPLOYED: Tue Dec 15 16:44:04 2026
NAMESPACE: wuum9c
STATUS: deployed
REVISION: 2

data:
  BACKEND_URL: http://python-backend:8642
  COMPUTE_DURATION: "5"
  CONCURRENT_REQUESTS: "3"
  REQUEST_INTERVAL: "10"

python-load-generator-6f5d7bc65c-r8w8x   1/1     Running            0                  50s
```

Eltávolítás:

```bash
helm uninstall webapp -n wuum9c
kubectl get all -n wuum9c
helm list -n wuum9c
```

```text
release "webapp" uninstalled

NAME                                     READY   STATUS    RESTARTS           AGE
pod/cowsay-deployment-5696c85994-8q4fh   2/2     Running   1850 (5m43s ago)   12d

NAME                     TYPE       CLUSTER-IP     EXTERNAL-IP   PORT(S)        AGE
service/cowsay-service   NodePort   10.108.29.68   <none>        80:30909/TCP   12d

NAME    NAMESPACE       REVISION        UPDATED STATUS  CHART   APP VERSION
```

Az uninstall a chart összes erőforrását törli: a három Deploymentet, a két Service-t, a két ConfigMapet és a HPA-t. A névtér megmarad, mert nem a chart része, ahogy a benne lévő korábbi cowsay feladat is.

Újratelepítés ugyanazzal a szkripttel:

```bash
./deploy.sh
curl http://10.254.0.88:30642/api/message
```

```text
Release "webapp" does not exist. Installing it now.
STATUS: deployed
REVISION: 1

{"application":"Kubernetes homework","message":"Hello from Python v2!"}
```
