# Wisecow | AccuKnox QA assessment

Mohd Azam · [QA results](docs/QA.md) · [Kubernetes and TLS pipeline](https://github.com/hackall3450/accuknox-qa-assessment/actions/runs/52098380282)

This repository packages [Rahul Jadhav’s Wisecow](https://github.com/nyrahul/wisecow) with its original Bash server and license. A successful request returns a random fortune in a cow illustration. Nginx terminates TLS and forwards HTTP to the Wisecow ClusterIP Service on port 4499.

## Reproduce the deployment

Use Linux or WSL2 with Docker running, kind, kubectl, OpenSSL, curl and Python 3.10+. Run from the repository root. The commands use a dedicated kind cluster called qa-lab. Skip cluster creation if it already exists. Check the current context before applying resources.

```sh
docker build -t wisecow:1.1 .
kind create cluster --name qa-lab --wait 180s
kubectl config use-context kind-qa-lab
kind load docker-image wisecow:1.1 --name qa-lab
kubectl apply -f k8s/deployment.yaml -f k8s/service.yaml
kubectl rollout status deployment/wisecow --timeout=120s
```

The deployment uses a locally loaded image with pull policy Never. The process runs as UID 999 and needs a writable /app for its response pipe. The image includes fortunes-min for the quote database.

### HTTPS

For a fresh checkout, create a local test certificate. Skip key generation if you already have the matching files. Keep the private key out of version control.

```sh
mkdir -p tls
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout tls/tls.key -out tls/tls.crt -subj /CN=wisecow.local -addext "subjectAltName=DNS:wisecow.local,DNS:localhost,IP:127.0.0.1"
chmod 600 tls/tls.key
kubectl create secret tls wisecow-tls --cert=tls/tls.crt --key=tls/tls.key --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f k8s/tls.yaml
kubectl rollout status deployment/wisecow-nginx --timeout=180s
kubectl port-forward --address 127.0.0.1 svc/wisecow-https 8443:443
```

Keep forwarding active. In another terminal at the repository root run the following checks. After replacing a certificate, restart the Nginx deployment to reload it.

```sh
curl --cacert tls/tls.crt https://127.0.0.1:8443/
python3 scripts/app_health.py https://127.0.0.1:8443/ --ca tls/tls.crt --contains '^__^' --count 10
```

## Monitoring scripts | Objectives 1 and 4

Both scripts use the Python standard library. Exit codes are 0 for success, 1 for an alert or failed check and 2 for configuration or sampling errors.

- Linux health samples CPU over one second, memory from MemAvailable, disk usage for the selected path and visible processes from /proc. Defaults alert above 80% CPU, 85% memory, 90% disk or 500 processes. Process names use Linux comm. WSL measurements describe the Linux environment. Omit --interval for a single sample.
- Application health checks exact HTTP status (default 200), verifies HTTPS certificates, and optionally checks the first MiB for a text marker. Redirects are evaluated directly. The timeout applies to socket operations. Sample percentages describe only the requested checks.

```sh
python3 scripts/system_health.py
python3 scripts/system_health.py --cpu 80 --memory 85 --disk 90 --path / --require dockerd --interval 30
```

Stop continuous monitoring with Ctrl+C. Run the isolated regression tests with OpenSSL installed.

```sh
python3 -B -m unittest discover -s tests -v
```

## Delivery and scope

A main push builds and smoke-tests a restricted Docker container, then publishes commit and latest tags to ghcr.io/hackall3450/accuknox-qa-assessment using the workflow token. The runner loads the built image into a temporary kind cluster, deploys the commit tag, tests Service connectivity, generates a short-lived certificate and checks HTTPS before cleanup. Publishing precedes the Kubernetes tests. The cluster is ephemeral and the local WSL deployment stays independent. A separate workflow tests the Python scripts.

The self-signed certificate is for local testing. The upstream connection inside the cluster uses plain HTTP. The original Netcat listener serves requests sequentially. See [QA results](docs/QA.md) for test scope and limitations.
